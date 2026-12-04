from datetime import datetime, time, timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from acervos.models import Exemplar, Livro
from alunos.models import Aluno

from .models import Emprestimo, SolicitacaoEmprestimo
from .services import aprovar_solicitacao, confirmar_retirada, recusar_solicitacao


class FluxoEmprestimosTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.professor = User.objects.create_user(
            username='professor-emprestimos',
            password='TesteSeguro!2026',
            is_staff=True,
        )
        aluno_user = User.objects.create_user(
            username='20268888001',
            password='SenhaAluno!2026',
            email='aluno@escolar.ifrn.edu.br',
        )
        self.aluno = Aluno.objects.create(
            user=aluno_user,
            nome='Aluno de Teste',
            matricula='20268888001',
            email_institucional='aluno@escolar.ifrn.edu.br',
        )
        self.livro = Livro.objects.create(titulo='Livro de Empréstimo', autor='Autoria')
        self.exemplar = Exemplar.objects.create(livro=self.livro)
        self.solicitacao = SolicitacaoEmprestimo.objects.create(
            aluno=self.aluno,
            exemplar=self.exemplar,
        )

    def test_aprovacao_registra_responsavel_e_reserva_exemplar(self):
        solicitacao = aprovar_solicitacao(self.solicitacao.pk, self.professor, 'Aprovada.')

        self.solicitacao.refresh_from_db()
        self.exemplar.refresh_from_db()
        self.assertEqual(solicitacao.status, SolicitacaoEmprestimo.Status.APROVADA)
        self.assertEqual(solicitacao.decidido_por, self.professor)
        self.assertIsNotNone(solicitacao.decidido_em)
        self.assertEqual(solicitacao.observacao_decisao, 'Aprovada.')
        self.assertEqual(self.exemplar.situacao, Exemplar.Status.RESERVADO)
        self.assertEqual(Emprestimo.objects.count(), 0)

    def test_recusa_registra_observacao_e_libera_exemplar(self):
        self.exemplar.situacao = Exemplar.Status.RESERVADO
        self.exemplar.save(update_fields=('situacao',))

        solicitacao = recusar_solicitacao(self.solicitacao.pk, self.professor, 'Exemplar indisponível.')

        self.solicitacao.refresh_from_db()
        self.exemplar.refresh_from_db()
        self.assertEqual(solicitacao.status, SolicitacaoEmprestimo.Status.RECUSADA)
        self.assertEqual(solicitacao.decidido_por, self.professor)
        self.assertEqual(solicitacao.observacao_decisao, 'Exemplar indisponível.')
        self.assertEqual(self.exemplar.situacao, Exemplar.Status.DISPONIVEL)
        self.assertEqual(Emprestimo.objects.count(), 0)

    def test_retirada_cria_emprestimo_e_atualiza_solicitacao_e_exemplar(self):
        aprovar_solicitacao(self.solicitacao.pk, self.professor)
        data_prevista = timezone.localdate() + timedelta(days=14)

        emprestimo = confirmar_retirada(self.solicitacao.pk, self.professor, data_prevista)

        self.solicitacao.refresh_from_db()
        self.exemplar.refresh_from_db()
        self.assertEqual(emprestimo.solicitacao_id, self.solicitacao.pk)
        self.assertEqual(emprestimo.exemplar_id, self.exemplar.pk)
        self.assertEqual(emprestimo.retirado_por, self.professor)
        self.assertEqual(emprestimo.previsto_devolucao_em, data_prevista)
        self.assertEqual(self.solicitacao.status, SolicitacaoEmprestimo.Status.RETIRADA)
        self.assertEqual(self.exemplar.situacao, Exemplar.Status.EMPRESTADO)
        self.assertEqual(Emprestimo.objects.filter(devolvido_em__isnull=True).count(), 1)

    def test_retirada_nao_pode_ser_confirmada_mais_de_uma_vez(self):
        aprovar_solicitacao(self.solicitacao.pk, self.professor)
        confirmar_retirada(
            self.solicitacao.pk,
            self.professor,
            timezone.localdate() + timedelta(days=14),
        )

        with self.assertRaises(ValidationError):
            confirmar_retirada(
                self.solicitacao.pk,
                self.professor,
                timezone.localdate() + timedelta(days=14),
            )

        self.assertEqual(Emprestimo.objects.filter(devolvido_em__isnull=True).count(), 1)

    def test_exemplar_com_emprestimo_ativo_nao_pode_ser_aprovado_para_outra_solicitacao(self):
        aprovar_solicitacao(self.solicitacao.pk, self.professor)
        confirmar_retirada(
            self.solicitacao.pk,
            self.professor,
            timezone.localdate() + timedelta(days=14),
        )
        segunda_solicitacao = SolicitacaoEmprestimo.objects.create(
            aluno=self.aluno,
            exemplar=self.exemplar,
        )

        with self.assertRaises(ValidationError):
            aprovar_solicitacao(segunda_solicitacao.pk, self.professor)

        self.assertEqual(Emprestimo.objects.filter(devolvido_em__isnull=True).count(), 1)
        segunda_solicitacao.refresh_from_db()
        self.assertEqual(segunda_solicitacao.status, SolicitacaoEmprestimo.Status.PENDENTE)

    def test_retirada_com_data_invalida_reverte_a_operacao(self):
        aprovar_solicitacao(self.solicitacao.pk, self.professor)

        with self.assertRaises(ValidationError):
            confirmar_retirada(
                self.solicitacao.pk,
                self.professor,
                timezone.localdate() - timedelta(days=1),
            )

        self.solicitacao.refresh_from_db()
        self.exemplar.refresh_from_db()
        self.assertEqual(self.solicitacao.status, SolicitacaoEmprestimo.Status.APROVADA)
        self.assertEqual(self.exemplar.situacao, Exemplar.Status.RESERVADO)
        self.assertEqual(Emprestimo.objects.count(), 0)

    def test_solicitacao_recusada_nao_pode_ser_aprovada(self):
        recusar_solicitacao(self.solicitacao.pk, self.professor)

        with self.assertRaises(ValidationError):
            aprovar_solicitacao(self.solicitacao.pk, self.professor)

        self.assertEqual(Emprestimo.objects.count(), 0)

    def test_tela_e_acoes_administrativas_exigem_is_staff(self):
        self.client.force_login(self.professor)
        self.assertEqual(self.client.get(reverse('emprestimos_lista')).status_code, 200)
        self.assertEqual(
            self.client.get(reverse('solicitacao_detalhe', args=[self.solicitacao.pk])).status_code,
            200,
        )

        User = get_user_model()
        aluno_user = User.objects.create_user(username='visitante', password='Senha!2026')
        self.client.force_login(aluno_user)
        self.assertEqual(self.client.get(reverse('emprestimos_lista')).status_code, 403)

    def test_busca_filtra_solicitacao_por_aluno_matricula_e_livro(self):
        self.client.force_login(self.professor)

        for termo in ('Aluno de Teste', '20268888001', 'Livro de Empréstimo'):
            with self.subTest(termo=termo):
                response = self.client.get(reverse('emprestimos_lista'), {'q': termo})
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'Aluno de Teste')

    def test_endpoint_de_decisao_chama_servico_e_registra_aprovacao(self):
        self.client.force_login(self.professor)
        response = self.client.post(
            reverse('solicitacao_decidir', args=[self.solicitacao.pk]),
            {'decisao': 'aprovar', 'observacao': 'Pode retirar.'},
        )

        self.assertEqual(response.status_code, 302)
        self.solicitacao.refresh_from_db()
        self.exemplar.refresh_from_db()
        self.assertEqual(self.solicitacao.status, SolicitacaoEmprestimo.Status.APROVADA)
        self.assertEqual(self.exemplar.situacao, Exemplar.Status.RESERVADO)

    def test_endpoint_de_decisao_recusa_e_registra_observacao(self):
        self.client.force_login(self.professor)
        response = self.client.post(
            reverse('solicitacao_decidir', args=[self.solicitacao.pk]),
            {'decisao': 'recusar', 'observacao': 'Não atende aos critérios.'},
        )

        self.assertEqual(response.status_code, 302)
        self.solicitacao.refresh_from_db()
        self.assertEqual(self.solicitacao.status, SolicitacaoEmprestimo.Status.RECUSADA)
        self.assertEqual(self.solicitacao.observacao_decisao, 'Não atende aos critérios.')

    def test_endpoint_confirma_retirada_com_data_de_devolucao(self):
        aprovar_solicitacao(self.solicitacao.pk, self.professor)
        self.client.force_login(self.professor)

        response = self.client.post(
            reverse('retirada_confirmar', args=[self.solicitacao.pk]),
            {'previsto_devolucao_em': (timezone.localdate() + timedelta(days=7)).isoformat()},
        )

        self.assertEqual(response.status_code, 302)
        self.solicitacao.refresh_from_db()
        self.exemplar.refresh_from_db()
        self.assertEqual(self.solicitacao.status, SolicitacaoEmprestimo.Status.RETIRADA)
        self.assertEqual(self.exemplar.situacao, Exemplar.Status.EMPRESTADO)
        self.assertTrue(Emprestimo.objects.filter(solicitacao=self.solicitacao).exists())


class RelatoriosEmprestimosTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.professor = User.objects.create_user(
            username='professor-relatorios', password='TesteSeguro!2026', is_staff=True,
        )
        self.aluno_user = User.objects.create_user(
            username='20267777001', password='SenhaAluno!2026',
        )
        self.aluno = Aluno.objects.create(
            user=self.aluno_user, nome='Estudante Relatório', matricula='20267777001',
            email_institucional='relatorio@escolar.ifrn.edu.br',
        )
        self.livro = Livro.objects.create(titulo='Circulação PNLD', autor='Autoria')
        self.exemplar = Exemplar.objects.create(livro=self.livro)
        self.client.force_login(self.professor)
        hoje = timezone.localdate()
        self.atrasado = self._criar_emprestimo(
            'atrasado', hoje - timedelta(days=8), hoje - timedelta(days=1),
        )
        self.proximo = self._criar_emprestimo(
            'proximo', hoje - timedelta(days=2), hoje + timedelta(days=2),
        )
        self.devolvido = self._criar_emprestimo(
            'devolvido', hoje - timedelta(days=20), hoje - timedelta(days=10),
            devolvido_em=timezone.now() - timedelta(days=9),
        )

    def _criar_emprestimo(self, username, retirada, prevista, devolvido_em=None):
        User = get_user_model()
        exemplar = Exemplar.objects.create(livro=self.livro)
        solicitacao = SolicitacaoEmprestimo.objects.create(
            aluno=self.aluno,
            exemplar=exemplar,
            status=SolicitacaoEmprestimo.Status.RETIRADA,
            decidido_em=timezone.now(),
            decidido_por=self.professor,
        )
        return Emprestimo.objects.create(
            solicitacao=solicitacao,
            exemplar=exemplar,
            retirado_em=timezone.make_aware(datetime.combine(retirada, time.min)),
            previsto_devolucao_em=prevista,
            devolvido_em=devolvido_em,
            retirado_por=self.professor,
            recebido_por=self.professor if devolvido_em else None,
        )

    def test_indicadores_e_lista_classificam_ativos_atrasados_e_devolvidos(self):
        response = self.client.get(reverse('relatorios_lista'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_emprestimos'], 3)
        self.assertEqual(response.context['total_ativos'], 2)
        self.assertEqual(response.context['total_devolvidos'], 1)
        self.assertEqual(response.context['total_atrasados'], 1)
        situacoes = {linha['situacao']['key'] for linha in response.context['linhas_emprestimos']}
        self.assertEqual(situacoes, {'atrasado', 'proximo', 'devolvido'})

    def test_filtros_de_retirada_livro_aluno_e_situacao(self):
        response = self.client.get(reverse('relatorios_lista'), {
            'retirada_inicio': timezone.localdate().isoformat(),
            'retirada_fim': timezone.localdate().isoformat(),
            'livro': self.livro.pk,
            'aluno': self.aluno.pk,
            'situacao': 'proximo',
        })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_emprestimos'], 0)
        response = self.client.get(reverse('relatorios_lista'), {
            'situacao': 'atrasado', 'livro': self.livro.pk, 'aluno': self.aluno.pk,
        })
        self.assertEqual(response.context['total_emprestimos'], 1)
        self.assertEqual(response.context['total_atrasados'], 1)

    def test_filtro_devolucao_e_exportacao_csv_respeitam_os_parametros(self):
        data_devolucao = timezone.localtime(self.devolvido.devolvido_em).date().isoformat()
        response = self.client.get(reverse('relatorios_lista'), {
            'devolucao_inicio': data_devolucao,
            'devolucao_fim': data_devolucao,
        })
        self.assertEqual(response.context['total_emprestimos'], 1)
        csv_response = self.client.get(reverse('relatorios_exportar'), {'situacao': 'atrasado'})
        self.assertEqual(csv_response.status_code, 200)
        self.assertEqual(csv_response['Content-Type'], 'text/csv; charset=utf-8')
        conteudo = csv_response.content.decode('utf-8-sig')
        self.assertIn('Estudante Relatório', conteudo)
        self.assertIn('Em atraso', conteudo)
        self.assertNotIn('Devolvido', conteudo)

    def test_relatorios_exigem_conta_staff_e_período_invertido_nao_consulta_dados(self):
        User = get_user_model()
        aluno = User.objects.create_user(username='visitante-relatorio', password='Senha!2026')
        self.client.force_login(aluno)
        self.assertEqual(self.client.get(reverse('relatorios_lista')).status_code, 403)

        self.client.force_login(self.professor)
        hoje = timezone.localdate()
        response = self.client.get(reverse('relatorios_lista'), {
            'retirada_inicio': (hoje + timedelta(days=1)).isoformat(),
            'retirada_fim': hoje.isoformat(),
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_emprestimos'], 0)
        self.assertTrue(response.context['form'].errors)
