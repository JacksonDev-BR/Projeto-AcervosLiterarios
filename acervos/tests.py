from datetime import timedelta
from io import BytesIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from alunos.models import Aluno
from emprestimos.models import Emprestimo, SolicitacaoEmprestimo

from .models import Exemplar, Livro


class BibliotecaViewsTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.professor = User.objects.create_user(
            username='professor',
            password='teste-seguro-123',
            is_staff=True,
        )
        self.client.force_login(self.professor)

    def dados_livro(self, **overrides):
        dados = {
            'titulo': 'Livro de teste',
            'autor': 'Autoria de teste',
            'editora': 'Editora de teste',
            'isbn': '9781234567890',
            'ano_publicacao': '2025',
            'sinopse': 'Registro temporário de teste.',
            'ativo': 'on',
            'quantidade_exemplares': '3',
        }
        dados.update(overrides)
        return dados

    def test_cadastro_cria_livro_e_exemplares_com_qr_exclusivos(self):
        response = self.client.post(reverse('livro_criar'), self.dados_livro())

        self.assertEqual(response.status_code, 302)
        livro = Livro.objects.get(titulo='Livro de teste')
        exemplares = list(livro.exemplares.all())
        self.assertEqual(len(exemplares), 3)
        self.assertEqual(len({exemplar.qr_id for exemplar in exemplares}), 3)
        self.assertTrue(all(exemplar.situacao == Exemplar.Status.DISPONIVEL for exemplar in exemplares))

    def test_falha_ao_criar_exemplares_reverte_livro(self):
        with patch('django.db.models.query.QuerySet.bulk_create', side_effect=RuntimeError('falha simulada')):
            with self.assertRaises(RuntimeError):
                self.client.post(reverse('livro_criar'), self.dados_livro())

        self.assertEqual(Livro.objects.count(), 0)
        self.assertEqual(Exemplar.objects.count(), 0)

    def test_edicao_atualiza_apenas_dados_cadastrais(self):
        livro = Livro.objects.create(titulo='Título original', autor='Autoria original')
        Exemplar.objects.create(livro=livro)
        dados = {
            'titulo': 'Título atualizado',
            'autor': 'Autoria atualizada',
            'editora': '',
            'isbn': '',
            'ano_publicacao': '',
            'sinopse': '',
            'ativo': 'on',
        }

        response = self.client.post(reverse('livro_editar', args=[livro.pk]), dados)

        self.assertEqual(response.status_code, 302)
        livro.refresh_from_db()
        self.assertEqual(livro.titulo, 'Título atualizado')
        self.assertEqual(livro.exemplares.count(), 1)

    def test_qr_png_usa_o_identificador_do_exemplar(self):
        livro = Livro.objects.create(titulo='Livro QR', autor='Autoria')
        exemplar = Exemplar.objects.create(livro=livro)

        with patch('acervos.views.qrcode.make') as make_qr:
            make_qr.return_value.save.side_effect = lambda stream, format: stream.write(b'png-de-teste')
            response = self.client.get(reverse('exemplar_qr', args=[exemplar.qr_id]))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'image/png')
        make_qr.assert_called_once_with(str(exemplar.qr_id), box_size=8, border=4)

    def test_qr_gerado_e_uma_imagem_png_legivel(self):
        livro = Livro.objects.create(titulo='Livro QR real', autor='Autoria')
        exemplar = Exemplar.objects.create(livro=livro)

        response = self.client.get(reverse('exemplar_qr', args=[exemplar.qr_id]))

        self.assertEqual(response.status_code, 200)
        imagem = Image.open(BytesIO(response.content))
        self.assertEqual(imagem.format, 'PNG')
        self.assertGreaterEqual(imagem.width, 100)

    def test_paginas_do_acervo_carregam_com_livro_cadastrado(self):
        livro = Livro.objects.create(titulo='Livro para telas', autor='Autoria')
        Exemplar.objects.create(livro=livro)
        urls = (
            reverse('biblioteca'),
            reverse('livro_criar'),
            reverse('livro_detalhe', args=[livro.pk]),
            reverse('livro_editar', args=[livro.pk]),
            reverse('livro_imprimir_qrcodes', args=[livro.pk]),
        )

        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_dashboard_aponta_para_a_tela_personalizada_do_acervo(self):
        response = self.client.get(reverse('dasshboard'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, f'href="{reverse("biblioteca")}"')

    def test_dashboard_calcula_emprestimo_ativo_e_atrasado(self):
        User = get_user_model()
        user = User.objects.create_user(
            username='20267777001',
            password='SenhaAluno!2026',
            email='dashboard@escolar.ifrn.edu.br',
        )
        aluno = Aluno.objects.create(
            user=user,
            nome='Aluno do Dashboard',
            matricula='20267777001',
            email_institucional='dashboard@escolar.ifrn.edu.br',
        )
        livro = Livro.objects.create(titulo='Livro em atraso', autor='Autoria')
        exemplar = Exemplar.objects.create(livro=livro, situacao=Exemplar.Status.EMPRESTADO)
        solicitacao = SolicitacaoEmprestimo.objects.create(
            aluno=aluno,
            exemplar=exemplar,
            status=SolicitacaoEmprestimo.Status.RETIRADA,
            decidido_em=timezone.now(),
            decidido_por=self.professor,
        )
        emprestimo = Emprestimo.objects.create(
            solicitacao=solicitacao,
            exemplar=exemplar,
            retirado_em=timezone.now() - timedelta(days=20),
            retirado_por=self.professor,
            previsto_devolucao_em=timezone.localdate() + timedelta(days=1),
        )
        Emprestimo.objects.filter(pk=emprestimo.pk).update(
            previsto_devolucao_em=timezone.localdate() - timedelta(days=1),
        )

        response = self.client.get(reverse('dasshboard'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_emprestimos_ativos'], 1)
        self.assertEqual(response.context['total_em_atraso'], 1)

    def test_conta_sem_permissao_administrativa_nao_acessa_biblioteca(self):
        User = get_user_model()
        aluno = User.objects.create_user(username='aluno', password='teste-seguro-123')
        self.client.force_login(aluno)

        response = self.client.get(reverse('biblioteca'))

        self.assertEqual(response.status_code, 403)
