from datetime import timedelta
from functools import wraps
from io import BytesIO

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Count, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
import qrcode

from .forms import CadastroLivroForm, LivroForm
from .models import Exemplar, Livro
from emprestimos.models import Emprestimo


def listar_tarefas(request):
    return render(request, 'tarefas/listar_tarefas.html')


@login_required(login_url='login')
def criar_tarefa(request):
    return render(request, 'tarefas/criar_tarefa.html')


@never_cache
@login_required(login_url='login')
def dasshboard(request):
    if not request.user.is_staff:
        raise PermissionDenied('Somente professores e administradores podem acessar o dashboard.')
    hoje = timezone.localdate()
    limite_proximo = hoje + timedelta(days=3)

    relacoes = ('solicitacao__aluno', 'exemplar__livro')
    ativos = list(
        Emprestimo.objects.filter(devolvido_em__isnull=True)
        .select_related(*relacoes)
        .order_by('-retirado_em')
    )
    retiradas_recentes = Emprestimo.objects.select_related(*relacoes).order_by('-retirado_em')[:6]
    devolucoes_recentes = (
        Emprestimo.objects.filter(devolvido_em__isnull=False)
        .select_related(*relacoes)
        .order_by('-devolvido_em')[:6]
    )

    linhas = []
    dados_modal = []
    for emprestimo in ativos:
        aluno = emprestimo.solicitacao.aluno
        if emprestimo.esta_em_atraso:
            status = {'key': 'atrasado', 'label': 'Em atraso', 'css': 'late'}
        elif emprestimo.previsto_devolucao_em <= limite_proximo:
            status = {'key': 'proximo', 'label': 'Devolução próxima', 'css': 'soon'}
        else:
            status = {'key': 'no_prazo', 'label': 'No prazo', 'css': 'ok'}

        linha = {
            'id': emprestimo.pk,
            'aluno': aluno,
            'livro': emprestimo.exemplar.livro,
            'exemplar': emprestimo.exemplar,
            'retirado_em': timezone.localtime(emprestimo.retirado_em),
            'previsto_devolucao_em': emprestimo.previsto_devolucao_em,
            'status': status,
        }
        linhas.append(linha)
        dados_modal.append({
            'id': emprestimo.pk,
            'nome': aluno.nome,
            'matricula': aluno.matricula,
            'email': aluno.email_institucional,
            'livro': emprestimo.exemplar.livro.titulo,
            'codigo': str(emprestimo.exemplar.qr_id),
            'retirada': timezone.localtime(emprestimo.retirado_em).strftime('%d/%m/%Y %H:%M'),
            'devolucao': emprestimo.previsto_devolucao_em.strftime('%d/%m/%Y'),
            'status': status['label'],
            'status_css': status['css'],
        })

    eventos = []
    for emprestimo in retiradas_recentes:
        aluno = emprestimo.solicitacao.aluno
        eventos.append({
            'data': emprestimo.retirado_em,
            'titulo': 'Retirada registrada',
            'detalhe': f'{aluno.nome} · {emprestimo.exemplar.livro.titulo}',
            'icone': '↙',
        })
    for emprestimo in devolucoes_recentes:
        aluno = emprestimo.solicitacao.aluno
        eventos.append({
            'data': emprestimo.devolvido_em,
            'titulo': 'Devolução confirmada',
            'detalhe': f'{aluno.nome} · {emprestimo.exemplar.livro.titulo}',
            'icone': '✓',
        })
    eventos.sort(key=lambda evento: evento['data'], reverse=True)
    eventos_recentes = [
        {
            **evento,
            'data_local': timezone.localtime(evento['data']),
        }
        for evento in eventos[:6]
    ]

    display_name = request.user.get_full_name().strip() or request.user.get_username()
    context = {
        'display_name': display_name,
        'profile_initials': ''.join(parte[0] for parte in display_name.split()[:2]).upper(),
        'profile_role': 'Administrador' if request.user.is_staff else 'Usuário autenticado',
        'linhas_emprestimos': linhas,
        'dados_modal': dados_modal,
        'eventos_recentes': eventos_recentes,
        'total_emprestimos_ativos': len(ativos),
        'total_devolucoes_proximas': sum(
            hoje <= item.previsto_devolucao_em <= limite_proximo for item in ativos
        ),
        'total_em_atraso': sum(item.esta_em_atraso for item in ativos),
        'total_exemplares_disponiveis': Exemplar.objects.filter(
            situacao=Exemplar.Status.DISPONIVEL,
        ).count(),
        'hoje': hoje,
    }
    return render(request, 'tarefas/dasshboard.html', context)


def professor_required(view_func):
    @wraps(view_func)
    def wrapped(request, *args, **kwargs):
        if not request.user.is_staff:
            raise PermissionDenied('Somente a conta administrativa do professor pode gerenciar o acervo.')
        return view_func(request, *args, **kwargs)

    return never_cache(login_required(wrapped, login_url='login'))


def _perfil_context(user):
    nome = user.get_full_name().strip() or user.get_username()
    return {
        'display_name': nome,
        'profile_initials': ''.join(parte[0] for parte in nome.split()[:2]).upper(),
        'profile_role': 'Professor / Administração' if user.is_staff else 'Usuário autenticado',
    }


@professor_required
def biblioteca(request):
    livros = Livro.objects.annotate(
        total_exemplares=Count('exemplares', distinct=True),
        exemplares_disponiveis=Count(
            'exemplares',
            filter=Q(exemplares__situacao=Exemplar.Status.DISPONIVEL),
            distinct=True,
        ),
        exemplares_emprestados=Count(
            'exemplares',
            filter=Q(exemplares__situacao=Exemplar.Status.EMPRESTADO),
            distinct=True,
        ),
    )

    termo = request.GET.get('q', '').strip()
    situacao = request.GET.get('situacao', '').strip()
    ativo = request.GET.get('ativo', '').strip()

    if termo:
        livros = livros.filter(
            Q(titulo__icontains=termo)
            | Q(autor__icontains=termo)
            | Q(isbn__icontains=termo)
        )
    if situacao in {choice for choice, _label in Exemplar.Status.choices}:
        livros = livros.filter(
            pk__in=Exemplar.objects.filter(situacao=situacao).values('livro_id')
        )
    if ativo == 'sim':
        livros = livros.filter(ativo=True)
    elif ativo == 'nao':
        livros = livros.filter(ativo=False)

    context = {
        **_perfil_context(request.user),
        'livros': livros,
        'termo': termo,
        'situacao_selecionada': situacao,
        'ativo_selecionado': ativo,
        'total_livros': Livro.objects.count(),
        'total_exemplares': Exemplar.objects.count(),
        'total_disponiveis': Exemplar.objects.filter(situacao=Exemplar.Status.DISPONIVEL).count(),
        'total_emprestados': Exemplar.objects.filter(situacao=Exemplar.Status.EMPRESTADO).count(),
        'status_exemplar': Exemplar.Status.choices,
    }
    return render(request, 'acervos/biblioteca.html', context)


@professor_required
def livro_criar(request):
    if request.method == 'POST':
        form = CadastroLivroForm(request.POST)
        if form.is_valid():
            quantidade = form.cleaned_data['quantidade_exemplares']
            with transaction.atomic():
                livro = form.save()
                Exemplar.objects.bulk_create([
                    Exemplar(livro=livro)
                    for _ in range(quantidade)
                ])
            return redirect('livro_detalhe', pk=livro.pk)
    else:
        form = CadastroLivroForm()

    return render(request, 'acervos/livro_form.html', {
        **_perfil_context(request.user),
        'form': form,
        'titulo_pagina': 'Cadastrar livro',
        'texto_botao': 'Cadastrar livro e exemplares',
    })


@professor_required
def livro_editar(request, pk):
    livro = get_object_or_404(Livro, pk=pk)
    if request.method == 'POST':
        form = LivroForm(request.POST, instance=livro)
        if form.is_valid():
            form.save()
            return redirect('livro_detalhe', pk=livro.pk)
    else:
        form = LivroForm(instance=livro)

    return render(request, 'acervos/livro_form.html', {
        **_perfil_context(request.user),
        'form': form,
        'livro': livro,
        'titulo_pagina': 'Editar cadastro do livro',
        'texto_botao': 'Salvar alterações',
    })


@professor_required
def livro_detalhe(request, pk):
    livro = get_object_or_404(Livro, pk=pk)
    exemplares = livro.exemplares.all()
    context = {
        **_perfil_context(request.user),
        'livro': livro,
        'exemplares': exemplares,
        'total_exemplares': exemplares.count(),
        'total_disponiveis': exemplares.filter(situacao=Exemplar.Status.DISPONIVEL).count(),
        'total_emprestados': exemplares.filter(situacao=Exemplar.Status.EMPRESTADO).count(),
        'total_reservados': exemplares.filter(situacao=Exemplar.Status.RESERVADO).count(),
        'total_inativos': exemplares.filter(situacao=Exemplar.Status.INATIVO).count(),
    }
    return render(request, 'acervos/livro_detalhe.html', context)


@professor_required
def livro_imprimir_qrcodes(request, pk):
    livro = get_object_or_404(Livro, pk=pk)
    return render(request, 'acervos/livro_qrcodes.html', {
        **_perfil_context(request.user),
        'livro': livro,
        'exemplares': livro.exemplares.all(),
    })


@professor_required
def exemplar_qr(request, qr_id):
    exemplar = get_object_or_404(Exemplar, qr_id=qr_id)
    imagem = qrcode.make(str(exemplar.qr_id), box_size=8, border=4)
    conteudo = BytesIO()
    imagem.save(conteudo, format='PNG')
    return HttpResponse(conteudo.getvalue(), content_type='image/png')
