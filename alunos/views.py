from functools import wraps

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache

from emprestimos.models import Emprestimo, SolicitacaoEmprestimo

from .forms import AlunoCadastroForm, AlunoCadastroPublicoForm, AlunoEdicaoForm
from .models import Aluno


def professor_required(view_func):
    @wraps(view_func)
    def wrapped(request, *args, **kwargs):
        if not request.user.is_staff:
            raise PermissionDenied('Somente a conta administrativa do professor pode gerenciar alunos.')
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
def lista_alunos(request):
    alunos = Aluno.objects.select_related('user').annotate(
        emprestimos_ativos=Count(
            'solicitacoes_emprestimo__emprestimo',
            filter=Q(solicitacoes_emprestimo__emprestimo__devolvido_em__isnull=True),
            distinct=True,
        ),
        solicitacoes_pendentes=Count(
            'solicitacoes_emprestimo',
            filter=Q(solicitacoes_emprestimo__status=SolicitacaoEmprestimo.Status.PENDENTE),
            distinct=True,
        ),
    )

    termo = request.GET.get('q', '').strip()
    conta = request.GET.get('conta', '').strip()
    emprestimo = request.GET.get('emprestimo', '').strip()
    solicitacao = request.GET.get('solicitacao', '').strip()

    if termo:
        alunos = alunos.filter(
            Q(nome__icontains=termo)
            | Q(matricula__icontains=termo)
            | Q(email_institucional__icontains=termo)
        )
    if conta == 'ativa':
        alunos = alunos.filter(user__is_active=True)
    elif conta == 'inativa':
        alunos = alunos.filter(user__is_active=False)
    if emprestimo == 'sim':
        alunos = alunos.filter(emprestimos_ativos__gt=0)
    elif emprestimo == 'nao':
        alunos = alunos.filter(emprestimos_ativos=0)
    if solicitacao == 'sim':
        alunos = alunos.filter(solicitacoes_pendentes__gt=0)
    elif solicitacao == 'nao':
        alunos = alunos.filter(solicitacoes_pendentes=0)

    context = {
        **_perfil_context(request.user),
        'alunos': alunos,
        'termo': termo,
        'conta_selecionada': conta,
        'emprestimo_selecionado': emprestimo,
        'solicitacao_selecionada': solicitacao,
        'total_alunos': Aluno.objects.count(),
        'alunos_ativos': Aluno.objects.filter(user__is_active=True).count(),
        'alunos_com_emprestimos_ativos': Emprestimo.objects.filter(
            devolvido_em__isnull=True,
        ).values('solicitacao__aluno_id').distinct().count(),
        'alunos_com_solicitacoes_pendentes': SolicitacaoEmprestimo.objects.filter(
            status=SolicitacaoEmprestimo.Status.PENDENTE,
        ).values('aluno_id').distinct().count(),
    }
    return render(request, 'alunos/lista_alunos.html', context)


@professor_required
def aluno_cadastrar(request):
    if request.method == 'POST':
        form = AlunoCadastroForm(request.POST)
        if form.is_valid():
            dados = form.cleaned_data
            User = get_user_model()
            partes_nome = dados['nome'].strip().split(maxsplit=1)
            try:
                with transaction.atomic():
                    user = User(
                        username=dados['matricula'],
                        email=dados['email_institucional'],
                        first_name=partes_nome[0],
                        last_name=partes_nome[1] if len(partes_nome) > 1 else '',
                        is_active=True,
                        is_staff=False,
                        is_superuser=False,
                    )
                    user.set_password(dados['senha_inicial'])
                    user.full_clean()
                    user.save()

                    aluno = form.save(commit=False)
                    aluno.user = user
                    aluno.full_clean()
                    aluno.save()
            except IntegrityError:
                form.add_error(None, 'Não foi possível criar a conta: matrícula ou e-mail já estão em uso.')
            except ValidationError as error:
                form.add_error(None, error.messages)
            else:
                return redirect('aluno_detalhe', pk=aluno.pk)
    else:
        form = AlunoCadastroForm()

    return render(request, 'alunos/aluno_form.html', {
        **_perfil_context(request.user),
        'form': form,
        'titulo_pagina': 'Cadastrar aluno',
        'texto_botao': 'Cadastrar aluno',
        'criando': True,
    })


@professor_required
def aluno_editar(request, pk):
    aluno = get_object_or_404(Aluno.objects.select_related('user'), pk=pk)
    if request.method == 'POST':
        form = AlunoEdicaoForm(request.POST, instance=aluno)
        if form.is_valid():
            try:
                with transaction.atomic():
                    aluno = form.save(commit=False)
                    aluno.full_clean()
                    aluno.save()

                    partes_nome = aluno.nome.strip().split(maxsplit=1)
                    user = aluno.user
                    user.username = aluno.matricula
                    user.first_name = partes_nome[0]
                    user.last_name = partes_nome[1] if len(partes_nome) > 1 else ''
                    user.is_active = form.cleaned_data['conta_ativa']
                    user.save(update_fields=['username', 'first_name', 'last_name', 'is_active'])
            except IntegrityError:
                form.add_error('matricula', 'A matrícula já está associada a outra conta.')
            except ValidationError as error:
                form.add_error(None, error.messages)
            else:
                return redirect('aluno_detalhe', pk=aluno.pk)
    else:
        form = AlunoEdicaoForm(instance=aluno)

    return render(request, 'alunos/aluno_form.html', {
        **_perfil_context(request.user),
        'form': form,
        'aluno': aluno,
        'titulo_pagina': 'Editar aluno',
        'texto_botao': 'Salvar alterações',
        'criando': False,
    })


@professor_required
def aluno_detalhe(request, pk):
    aluno = get_object_or_404(Aluno.objects.select_related('user'), pk=pk)
    historico = list(
        Emprestimo.objects.filter(solicitacao__aluno=aluno)
        .select_related('solicitacao', 'exemplar__livro')
        .order_by('-retirado_em')
    )
    emprestimos_ativos = [emprestimo for emprestimo in historico if emprestimo.esta_ativo]
    return render(request, 'alunos/aluno_detalhe.html', {
        **_perfil_context(request.user),
        'aluno': aluno,
        'historico_emprestimos': historico,
        'emprestimos_ativos': emprestimos_ativos,
    })


@never_cache
def aluno_autocadastro(request):
    if request.user.is_authenticated:
        return redirect('dasshboard' if request.user.is_staff else 'aluno_area')

    form = AlunoCadastroPublicoForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        dados = form.cleaned_data
        User = get_user_model()
        partes_nome = dados['nome'].split(maxsplit=1)
        try:
            with transaction.atomic():
                user = User(
                    username=dados['matricula'],
                    email=dados['email_institucional'],
                    first_name=partes_nome[0],
                    last_name=partes_nome[1] if len(partes_nome) > 1 else '',
                    is_active=True,
                    is_staff=False,
                    is_superuser=False,
                )
                user.set_password(dados['senha'])
                user.full_clean()
                user.save()

                aluno = Aluno(
                    user=user,
                    nome=dados['nome'],
                    matricula=dados['matricula'],
                    email_institucional=dados['email_institucional'],
                    turma=dados['turma'],
                    turno=dados['turno'],
                )
                aluno.full_clean()
                aluno.save()
        except IntegrityError:
            form.add_error(None, 'Não foi possível criar a conta: matrícula ou e-mail já está em uso.')
        except ValidationError as error:
            form.add_error(None, error.messages)
        else:
            messages.success(request, 'Cadastro concluído. Entre com sua matrícula e senha.')
            return redirect('login')

    return render(request, 'usuarios/cadastro_aluno.html', {'form': form})
