from datetime import timedelta

from django.contrib.auth import authenticate, get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from acervos.models import Exemplar, Livro
from emprestimos.models import Emprestimo, SolicitacaoEmprestimo

from .models import Aluno


class AlunosViewsTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.professor = User.objects.create_user(
            username='professor',
            password='TesteSeguro!2026',
            is_staff=True,
        )
        self.client.force_login(self.professor)

    def dados_aluno(self, **overrides):
        dados = {
            'nome': 'Estudante de Teste',
            'matricula': '20269999001',
            'email_institucional': ' ESTUDANTE.TESTE@ESCOLAR.IFRN.EDU.BR ',
            'senha_inicial': 'InicialSegura!7852',
            'confirmar_senha': 'InicialSegura!7852',
        }
        dados.update(overrides)
        return dados

    def test_cadastro_cria_aluno_e_conta_vinculada_com_email_normalizado(self):
        response = self.client.post(reverse('aluno_cadastrar'), self.dados_aluno())

        self.assertEqual(response.status_code, 302)
        aluno = Aluno.objects.get(matricula='20269999001')
        self.assertEqual(aluno.email_institucional, 'estudante.teste@escolar.ifrn.edu.br')
        self.assertEqual(aluno.user.username, aluno.matricula)
        self.assertEqual(aluno.user.email, aluno.email_institucional)
        self.assertFalse(aluno.user.is_staff)
        self.assertFalse(aluno.user.is_superuser)
        self.assertTrue(aluno.user.check_password('InicialSegura!7852'))
        self.assertEqual(
            authenticate(username=aluno.matricula, password='InicialSegura!7852'),
            aluno.user,
        )

    def test_cadastro_nao_reutiliza_ou_modifica_user_existente(self):
        User = get_user_model()
        existing = User.objects.create_user(
            username='20269999001',
            password='SenhaExistente!2026',
            email='outro@escolar.ifrn.edu.br',
        )
        senha_antes = existing.password
        quantidade_antes = User.objects.count()

        response = self.client.post(reverse('aluno_cadastrar'), self.dados_aluno())

        self.assertEqual(response.status_code, 200)
        existing.refresh_from_db()
        self.assertEqual(existing.password, senha_antes)
        self.assertEqual(User.objects.count(), quantidade_antes)
        self.assertEqual(Aluno.objects.count(), 0)

    def test_cadastro_recusa_email_ja_associado_a_outra_conta(self):
        User = get_user_model()
        User.objects.create_user(
            username='outra-conta',
            password='SenhaExistente!2026',
            email='estudante.teste@escolar.ifrn.edu.br',
        )
        quantidade_antes = User.objects.count()

        response = self.client.post(reverse('aluno_cadastrar'), self.dados_aluno())

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Aluno.objects.count(), 0)
        self.assertEqual(User.objects.count(), quantidade_antes)

    def test_edicao_sincroniza_matricula_email_e_desativa_sem_apagar_perfil(self):
        User = get_user_model()
        user = User.objects.create_user(
            username='20269999002',
            password='InicialSegura!7852',
            email='antigo@escolar.ifrn.edu.br',
        )
        aluno = Aluno.objects.create(
            user=user,
            nome='Nome Antigo',
            matricula='20269999002',
            email_institucional='antigo@escolar.ifrn.edu.br',
        )
        response = self.client.post(reverse('aluno_editar', args=[aluno.pk]), {
            'nome': 'Nome Atualizado',
            'matricula': '20269999003',
            'email_institucional': ' NOVO@ESCOLAR.IFRN.EDU.BR ',
            'conta_ativa': '',
        })

        self.assertEqual(response.status_code, 302)
        aluno.refresh_from_db()
        user.refresh_from_db()
        self.assertEqual(aluno.matricula, '20269999003')
        self.assertEqual(user.username, '20269999003')
        self.assertEqual(user.email, 'novo@escolar.ifrn.edu.br')
        self.assertFalse(user.is_active)
        self.assertEqual(Aluno.objects.count(), 1)

    def test_detalhe_apresenta_emprestimo_relacionado_ao_aluno(self):
        aluno = Aluno.objects.create(
            user=get_user_model().objects.create_user(
                username='20269999004', password='InicialSegura!7852',
                email='detalhe@escolar.ifrn.edu.br',
            ),
            nome='Estudante com Livro',
            matricula='20269999004',
            email_institucional='detalhe@escolar.ifrn.edu.br',
        )
        livro = Livro.objects.create(titulo='Livro Relacionado', autor='Autoria')
        exemplar = Exemplar.objects.create(livro=livro)
        solicitacao = SolicitacaoEmprestimo.objects.create(
            aluno=aluno,
            exemplar=exemplar,
            status=SolicitacaoEmprestimo.Status.APROVADA,
            decidido_em=timezone.now(),
            decidido_por=self.professor,
        )
        Emprestimo.objects.create(
            solicitacao=solicitacao,
            exemplar=exemplar,
            retirado_em=timezone.now(),
            previsto_devolucao_em=timezone.localdate() + timedelta(days=10),
        )

        response = self.client.get(reverse('aluno_detalhe', args=[aluno.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Livro Relacionado')
        self.assertEqual(len(response.context['emprestimos_ativos']), 1)

        lista = self.client.get(reverse('alunos_lista'))
        aluno_na_lista = next(
            item for item in lista.context['alunos'] if item.pk == aluno.pk
        )
        self.assertEqual(aluno_na_lista.emprestimos_ativos, 1)

    def test_paginas_de_alunos_carregam(self):
        user = get_user_model().objects.create_user(
            username='20269999005', password='InicialSegura!7852',
            email='pagina@escolar.ifrn.edu.br',
        )
        aluno = Aluno.objects.create(
            user=user,
            nome='Estudante de Página',
            matricula='20269999005',
            email_institucional='pagina@escolar.ifrn.edu.br',
        )
        urls = (
            reverse('alunos_lista'),
            reverse('aluno_cadastrar'),
            reverse('aluno_detalhe', args=[aluno.pk]),
            reverse('aluno_editar', args=[aluno.pk]),
        )
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_usuario_sem_is_staff_nao_pode_gerenciar_alunos(self):
        User = get_user_model()
        aluno = User.objects.create_user(username='usuario-comum', password='Senha!2026')
        self.client.force_login(aluno)

        self.assertEqual(self.client.get(reverse('alunos_lista')).status_code, 403)

    def dados_autocadastro(self, **overrides):
        dados = {
            'nome': 'Estudante Novo PNLD',
            'matricula': '000000009876',
            'email_institucional': ' NOVO@ESCOLAR.IFRN.EDU.BR ',
            'turma': 'INFO 2B',
            'turno': 'vespertino',
            'senha': 'Cadastro!Seguro2026',
            'confirmar_senha': 'Cadastro!Seguro2026',
        }
        dados.update(overrides)
        return dados

    def test_autocadastro_cria_user_e_aluno_atomicos_com_matricula_com_zeros(self):
        self.client.logout()
        response = self.client.post(reverse('aluno_autocadastro'), self.dados_autocadastro())

        self.assertRedirects(response, reverse('login'))
        aluno = Aluno.objects.get(matricula='000000009876')
        self.assertEqual(aluno.user.username, '000000009876')
        self.assertEqual(aluno.user.email, 'novo@escolar.ifrn.edu.br')
        self.assertEqual(aluno.email_institucional, 'novo@escolar.ifrn.edu.br')
        self.assertEqual(aluno.turma, 'INFO 2B')
        self.assertEqual(aluno.turno, 'vespertino')
        self.assertFalse(aluno.user.is_staff)
        self.assertFalse(aluno.user.is_superuser)
        self.assertTrue(aluno.user.check_password('Cadastro!Seguro2026'))

    def test_autocadastro_rejeita_matricula_email_duplicado_e_senha_divergente(self):
        self.client.logout()
        User = get_user_model()
        existente = User.objects.create_user(
            username='000000009876', password='SenhaExistente!2026',
            email='diferente@escolar.ifrn.edu.br',
        )
        hash_antes = existente.password
        response = self.client.post(reverse('aluno_autocadastro'), self.dados_autocadastro())
        self.assertEqual(response.status_code, 200)
        existente.refresh_from_db()
        self.assertEqual(existente.password, hash_antes)
        self.assertEqual(Aluno.objects.count(), 0)

        response = self.client.post(reverse('aluno_autocadastro'), self.dados_autocadastro(
            matricula='000000009877', confirmar_senha='outra-senha',
        ))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Aluno.objects.count(), 0)

    def test_autocadastro_vazio_mostra_validacao_sem_criar_conta(self):
        self.client.logout()
        response = self.client.post(reverse('aluno_autocadastro'), {})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Aluno.objects.count(), 0)
