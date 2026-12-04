import re
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from alunos.models import Aluno
from .models import PasswordRecoveryChallenge


class AuthenticationTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.professor = User.objects.create_user(
            username='docente', email='docente@ifrn.edu.br', password='SenhaSegura!2026',
            is_staff=True,
        )
        self.student_user = User.objects.create_user(
            username='00001234', email='aluna@escolar.ifrn.edu.br', password='SenhaSegura!2026',
        )
        self.aluno = Aluno.objects.create(
            user=self.student_user, nome='Aluna PNLD', matricula='00001234',
            email_institucional='aluna@escolar.ifrn.edu.br', turma='INFO 1A', turno='matutino',
        )

    def test_professor_login_username_e_email_redireciona_dashboard(self):
        for identifier in ('docente', 'docente@ifrn.edu.br'):
            with self.subTest(identifier=identifier):
                response = self.client.post(reverse('login'), {
                    'perfil': 'professor', 'identifier': identifier, 'password': 'SenhaSegura!2026',
                })
                self.assertRedirects(response, reverse('dasshboard'))
                self.client.post(reverse('logout'))

    def test_aluno_login_por_matricula_ou_email_redireciona_area_do_aluno(self):
        for identifier in ('00001234', 'aluna@escolar.ifrn.edu.br'):
            with self.subTest(identifier=identifier):
                response = self.client.post(reverse('login'), {
                    'perfil': 'aluno', 'identifier': identifier, 'password': 'SenhaSegura!2026',
                })
                self.assertRedirects(response, reverse('aluno_area'))
                self.client.post(reverse('logout'))

    def test_perfil_impede_login_cruzado_e_conta_sem_perfil(self):
        response = self.client.post(reverse('login'), {
            'perfil': 'aluno', 'identifier': 'docente', 'password': 'SenhaSegura!2026',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Não foi possível entrar')
        response = self.client.post(reverse('login'), {
            'perfil': 'professor', 'identifier': '00001234', 'password': 'SenhaSegura!2026',
        })
        self.assertEqual(response.status_code, 200)

    def test_aluno_nao_acessa_rotas_administrativas_e_logout_fecha_sessao(self):
        self.client.force_login(self.student_user)
        for name in ('dasshboard', 'biblioteca', 'alunos_lista', 'emprestimos_lista', 'relatorios_lista'):
            with self.subTest(route=name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 403)
        self.client.post(reverse('logout'))
        response = self.client.get(reverse('aluno_area'))
        self.assertRedirects(response, f"{reverse('login')}?next={reverse('aluno_area')}")

    def test_area_aluno_tem_estado_vazio_simples_e_autenticado(self):
        self.client.force_login(self.student_user)
        response = self.client.get(reverse('aluno_area'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '00001234')
        self.assertContains(response, 'INFO 1A')

    def test_conta_sem_perfil_aluno_encerra_sessao_e_volta_ao_login(self):
        orphan = get_user_model().objects.create_user(
            username='conta-sem-perfil', password='SenhaSegura!2026',
        )
        self.client.force_login(orphan)
        response = self.client.get(reverse('aluno_area'), follow=True)
        self.assertRedirects(response, reverse('login'))
        self.assertContains(response, 'não está vinculada a um perfil de aluno')
        self.assertNotIn('_auth_user_id', self.client.session)


@override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class PasswordRecoveryTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(
            username='prof-recuperacao', email='prof@ifrn.edu.br', password='SenhaAntiga!2026',
            is_staff=True,
        )

    def _solicitar_codigo(self, email='prof@ifrn.edu.br'):
        response = self.client.post(reverse('recuperar_senha'), {'email': email}, follow=True)
        self.assertContains(response, 'Se houver uma conta ativa com esse e-mail')
        return response

    def _codigo_enviado(self):
        match = re.search(r'(?<!\d)\d{6}(?!\d)', mail.outbox[-1].body)
        self.assertIsNotNone(match)
        return match.group()

    def test_codigo_hash_expira_e_permite_alterar_senha_uma_vez(self):
        self._solicitar_codigo(' PROF@IFRN.EDU.BR ')
        codigo = self._codigo_enviado()
        desafio = PasswordRecoveryChallenge.objects.get(user=self.user)
        self.assertNotEqual(desafio.code_digest, codigo)
        self.assertEqual(desafio.expires_at - desafio.created_at, timedelta(minutes=10))

        response = self.client.post(reverse('recuperacao_codigo'), {'codigo': codigo})
        self.assertRedirects(response, reverse('recuperacao_nova_senha'))
        desafio.refresh_from_db()
        self.assertIsNotNone(desafio.used_at)
        self.assertEqual(desafio.code_digest, '')

        response = self.client.post(reverse('recuperacao_nova_senha'), {
            'new_password1': 'NovaSenha!Segura2026',
            'new_password2': 'NovaSenha!Segura2026',
        })
        self.assertRedirects(response, reverse('login'))
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('NovaSenha!Segura2026'))
        self.assertIsNone(self.client.session.get('pnld_recovery_user_id'))

    def test_email_desconhecido_nao_revela_existencia_e_nao_envia(self):
        response = self._solicitar_codigo('nao-existe@ifrn.edu.br')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(mail.outbox, [])
        self.assertEqual(PasswordRecoveryChallenge.objects.count(), 1)
        self.assertEqual(PasswordRecoveryChallenge.objects.first().code_digest, '')

    def test_codigo_bloqueia_apos_cinco_tentativas(self):
        self._solicitar_codigo()
        codigo_valido = self._codigo_enviado()
        for _ in range(5):
            self.client.post(reverse('recuperacao_codigo'), {'codigo': '000000'})
        challenge = PasswordRecoveryChallenge.objects.get(user=self.user)
        self.assertEqual(challenge.attempt_count, 5)
        response = self.client.post(reverse('recuperacao_codigo'), {'codigo': codigo_valido})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Código inválido')

    def test_reenvio_tem_intervalo_e_nao_envia_codigo_duplicado(self):
        self._solicitar_codigo()
        primeiro_codigo = self._codigo_enviado()
        self._solicitar_codigo()
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(self._codigo_enviado(), primeiro_codigo)

    def test_codigo_expirado_nao_e_aceito(self):
        self._solicitar_codigo()
        codigo = self._codigo_enviado()
        PasswordRecoveryChallenge.objects.filter(user=self.user).update(
            expires_at=timezone.now() - timedelta(seconds=1),
        )
        response = self.client.post(reverse('recuperacao_codigo'), {'codigo': codigo})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Código inválido')

    def test_post_vazio_nao_revela_conta_nem_gera_erro_de_servidor(self):
        self.assertEqual(self.client.post(reverse('recuperar_senha'), {}).status_code, 200)
        self.assertEqual(self.client.post(reverse('recuperacao_codigo'), {}).status_code, 200)
