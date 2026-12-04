from datetime import timedelta
from functools import wraps
import csv

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.db.models.functions import TruncMonth
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from .forms import ConfirmarRetiradaForm, ObservacaoDecisaoForm, RelatorioEmprestimosFiltroForm
from .models import Emprestimo, SolicitacaoEmprestimo
from .services import aprovar_solicitacao, confirmar_retirada, recusar_solicitacao


def professor_required(view_func):
    @wraps(view_func)
    def wrapped(request, *args, **kwargs):
        if not request.user.is_staff:
            raise PermissionDenied('Somente a conta administrativa do professor pode gerenciar empréstimos.')
        return view_func(request, *args, **kwargs)

    return never_cache(login_required(wrapped, login_url='login'))


def _perfil_context(user):
    nome = user.get_full_name().strip() or user.get_username()
    return {
        'display_name': nome,
        'profile_initials': ''.join(parte[0] for parte in nome.split()[:2]).upper(),
        'profile_role': 'Professor / Administração' if user.is_staff else 'Usuário autenticado',
    }


def _situacao_emprestimo(emprestimo, hoje):
    if emprestimo.devolvido_em:
        return {'key': 'devolvido', 'label': 'Devolvido', 'css': 'ok'}
    if emprestimo.previsto_devolucao_em < hoje:
        return {'key': 'atrasado', 'label': 'Em atraso', 'css': 'late'}
    if emprestimo.previsto_devolucao_em <= hoje + timedelta(days=3):
        return {'key': 'proximo', 'label': 'Próximo do vencimento', 'css': 'soon'}
    return {'key': 'andamento', 'label': 'Em andamento', 'css': 'ok'}


@professor_required
def lista_emprestimos(request):
    hoje = timezone.localdate()
    termo = request.GET.get('q', '').strip()
    status_solicitacao = request.GET.get('solicitacao', '').strip()
    status_emprestimo = request.GET.get('emprestimo', '').strip()

    solicitacoes = SolicitacaoEmprestimo.objects.select_related(
        'aluno', 'exemplar__livro', 'decidido_por',
    )
    if termo:
        solicitacoes = solicitacoes.filter(
            Q(aluno__nome__icontains=termo)
            | Q(aluno__matricula__icontains=termo)
            | Q(exemplar__livro__titulo__icontains=termo)
        )
    valid_request_statuses = {value for value, _label in SolicitacaoEmprestimo.Status.choices}
    if status_solicitacao in valid_request_statuses:
        solicitacoes = solicitacoes.filter(status=status_solicitacao)

    emprestimos = Emprestimo.objects.select_related(
        'solicitacao__aluno', 'exemplar__livro', 'retirado_por',
    )
    if termo:
        emprestimos = emprestimos.filter(
            Q(solicitacao__aluno__nome__icontains=termo)
            | Q(solicitacao__aluno__matricula__icontains=termo)
            | Q(exemplar__livro__titulo__icontains=termo)
        )

    linhas_emprestimos = []
    for emprestimo in emprestimos:
        situacao = _situacao_emprestimo(emprestimo, hoje)
        if status_emprestimo and situacao['key'] != status_emprestimo:
            continue
        linhas_emprestimos.append({'emprestimo': emprestimo, 'situacao': situacao})

    context = {
        **_perfil_context(request.user),
        'solicitacoes': solicitacoes,
        'linhas_emprestimos': linhas_emprestimos,
        'termo': termo,
        'status_solicitacao_selecionado': status_solicitacao,
        'status_emprestimo_selecionado': status_emprestimo,
        'status_solicitacao_choices': SolicitacaoEmprestimo.Status.choices,
        'total_pendentes': SolicitacaoEmprestimo.objects.filter(
            status=SolicitacaoEmprestimo.Status.PENDENTE,
        ).count(),
        'aguardando_retirada': SolicitacaoEmprestimo.objects.filter(
            status=SolicitacaoEmprestimo.Status.APROVADA,
            emprestimo__isnull=True,
        ).count(),
        'total_ativos': Emprestimo.objects.filter(devolvido_em__isnull=True).count(),
        'total_atrasados': Emprestimo.objects.filter(
            devolvido_em__isnull=True,
            previsto_devolucao_em__lt=hoje,
        ).count(),
        'hoje': hoje,
    }
    return render(request, 'emprestimos/lista_emprestimos.html', context)


def _solicitacao_context(request, solicitacao, retirada_form=None):
    emprestimo = Emprestimo.objects.select_related(
        'exemplar__livro', 'retirado_por',
    ).filter(solicitacao=solicitacao).first()
    return {
        **_perfil_context(request.user),
        'solicitacao': solicitacao,
        'emprestimo': emprestimo,
        'decisao_form': ObservacaoDecisaoForm(),
        'retirada_form': retirada_form or ConfirmarRetiradaForm(),
    }


@professor_required
def solicitacao_detalhe(request, pk):
    solicitacao = get_object_or_404(
        SolicitacaoEmprestimo.objects.select_related(
            'aluno', 'exemplar__livro', 'decidido_por',
        ),
        pk=pk,
    )
    return render(request, 'emprestimos/solicitacao_detalhe.html',
                  _solicitacao_context(request, solicitacao))


@professor_required
@require_POST
def solicitacao_decidir(request, pk):
    solicitacao = get_object_or_404(SolicitacaoEmprestimo, pk=pk)
    form = ObservacaoDecisaoForm(request.POST)
    decisao = request.POST.get('decisao')
    if not form.is_valid():
        messages.error(request, 'Revise os dados da decisão e tente novamente.')
        return redirect('solicitacao_detalhe', pk=pk)

    try:
        if decisao == 'aprovar':
            aprovar_solicitacao(pk, request.user, form.cleaned_data['observacao'])
            messages.success(request, 'Solicitação aprovada; o exemplar ficou reservado para retirada.')
        elif decisao == 'recusar':
            recusar_solicitacao(pk, request.user, form.cleaned_data['observacao'])
            messages.success(request, 'Solicitação recusada e decisão registrada.')
        else:
            messages.error(request, 'Ação de decisão inválida.')
    except ValidationError as error:
        messages.error(request, ' '.join(error.messages))
    return redirect('solicitacao_detalhe', pk=pk)


@professor_required
@require_POST
def retirada_confirmar(request, pk):
    solicitacao = get_object_or_404(
        SolicitacaoEmprestimo.objects.select_related(
            'aluno', 'exemplar__livro', 'decidido_por',
        ),
        pk=pk,
    )
    form = ConfirmarRetiradaForm(request.POST)
    if form.is_valid():
        try:
            confirmar_retirada(
                pk,
                request.user,
                form.cleaned_data['previsto_devolucao_em'],
            )
        except ValidationError as error:
            form.add_error(None, error.messages)
        else:
            messages.success(request, 'Retirada física confirmada; empréstimo registrado.')
            return redirect('solicitacao_detalhe', pk=pk)

    return render(
        request,
        'emprestimos/solicitacao_detalhe.html',
        _solicitacao_context(request, solicitacao, retirada_form=form),
        status=400,
    )


def _relatorio_filtrado(params):
    form = RelatorioEmprestimosFiltroForm(params)
    base = Emprestimo.objects.select_related(
        'solicitacao__aluno', 'exemplar__livro', 'retirado_por', 'recebido_por',
    )
    if not form.is_valid():
        return form, base.none()

    dados = form.cleaned_data
    if dados['retirada_inicio']:
        base = base.filter(retirado_em__date__gte=dados['retirada_inicio'])
    if dados['retirada_fim']:
        base = base.filter(retirado_em__date__lte=dados['retirada_fim'])
    if dados['devolucao_inicio']:
        base = base.filter(devolvido_em__date__gte=dados['devolucao_inicio'])
    if dados['devolucao_fim']:
        base = base.filter(devolvido_em__date__lte=dados['devolucao_fim'])
    if dados['livro']:
        base = base.filter(exemplar__livro=dados['livro'])
    if dados['aluno']:
        base = base.filter(solicitacao__aluno=dados['aluno'])

    hoje = timezone.localdate()
    situacao = dados['situacao']
    if situacao == 'devolvido':
        base = base.filter(devolvido_em__isnull=False)
    elif situacao == 'atrasado':
        base = base.filter(devolvido_em__isnull=True, previsto_devolucao_em__lt=hoje)
    elif situacao == 'proximo':
        base = base.filter(
            devolvido_em__isnull=True,
            previsto_devolucao_em__gte=hoje,
            previsto_devolucao_em__lte=hoje + timedelta(days=3),
        )
    elif situacao == 'andamento':
        base = base.filter(
            devolvido_em__isnull=True,
            previsto_devolucao_em__gt=hoje + timedelta(days=3),
        )
    return form, base


def _status_relatorio(emprestimo, hoje):
    if emprestimo.devolvido_em:
        return {'key': 'devolvido', 'label': 'Devolvido', 'css': 'ok'}
    if emprestimo.previsto_devolucao_em < hoje:
        return {'key': 'atrasado', 'label': 'Em atraso', 'css': 'late'}
    if emprestimo.previsto_devolucao_em <= hoje + timedelta(days=3):
        return {'key': 'proximo', 'label': 'Próximo do vencimento', 'css': 'soon'}
    return {'key': 'andamento', 'label': 'Em andamento', 'css': 'ok'}


def _relatorio_context(request, form, emprestimos):
    hoje = timezone.localdate()
    total = emprestimos.count()
    total_devolvidos = emprestimos.filter(devolvido_em__isnull=False).count()
    total_ativos = emprestimos.filter(devolvido_em__isnull=True).count()
    total_atrasados = emprestimos.filter(
        devolvido_em__isnull=True, previsto_devolucao_em__lt=hoje,
    ).count()

    livros = list(emprestimos.values(
        'exemplar__livro_id', 'exemplar__livro__titulo',
    ).annotate(total=Count('pk')).order_by('-total', 'exemplar__livro__titulo')[:10])
    max_livros = max((item['total'] for item in livros), default=0)
    for item in livros:
        item['percentual'] = round(item['total'] * 100 / max_livros) if max_livros else 0

    meses = list(emprestimos.annotate(mes=TruncMonth('retirado_em')).values('mes')
                 .annotate(total=Count('pk')).order_by('mes'))
    max_mes = max((item['total'] for item in meses), default=0)
    for item in meses:
        item['rotulo'] = item['mes'].strftime('%b/%Y') if item['mes'] else '—'
        item['percentual'] = round(item['total'] * 100 / max_mes) if max_mes else 0

    alunos = list(emprestimos.values(
        'solicitacao__aluno_id', 'solicitacao__aluno__nome',
        'solicitacao__aluno__matricula',
    ).annotate(
        total=Count('pk'),
        ativos=Count('pk', filter=Q(devolvido_em__isnull=True)),
        atrasados=Count('pk', filter=Q(
            devolvido_em__isnull=True, previsto_devolucao_em__lt=hoje,
        )),
    ).order_by('-total', 'solicitacao__aluno__nome')[:10])

    page_obj = Paginator(emprestimos, 50).get_page(request.GET.get('page'))
    linhas = [
        {'emprestimo': item, 'situacao': _status_relatorio(item, hoje)}
        for item in page_obj.object_list
    ]
    return {
        **_perfil_context(request.user),
        'active_page': 'relatorios',
        'form': form,
        'form_erro': not form.is_valid(),
        'total_emprestimos': total,
        'total_ativos': total_ativos,
        'total_devolvidos': total_devolvidos,
        'total_atrasados': total_atrasados,
        'livros_populares': livros,
        'emprestimos_por_mes': meses,
        'alunos_destaque': alunos,
        'linhas_emprestimos': linhas,
        'page_obj': page_obj,
        'hoje': hoje,
        'query_string': request.GET.copy(),
    }


@professor_required
def relatorios_lista(request):
    form, emprestimos = _relatorio_filtrado(request.GET)
    return render(
        request, 'emprestimos/relatorios.html',
        _relatorio_context(request, form, emprestimos),
    )


@professor_required
def relatorios_exportar(request):
    form, emprestimos = _relatorio_filtrado(request.GET)
    if not form.is_valid():
        return redirect('relatorios_lista')

    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="relatorio-emprestimos.csv"'
    response.write('\ufeff')
    writer = csv.writer(response, delimiter=';')
    writer.writerow([
        'Aluno', 'Matrícula', 'Livro', 'Exemplar', 'Retirada',
        'Devolução prevista', 'Devolução efetiva', 'Situação',
    ])
    hoje = timezone.localdate()
    for item in emprestimos.iterator(chunk_size=500):
        writer.writerow([
            item.solicitacao.aluno.nome,
            item.solicitacao.aluno.matricula,
            item.exemplar.livro.titulo,
            str(item.exemplar.qr_id),
            timezone.localtime(item.retirado_em).strftime('%d/%m/%Y %H:%M'),
            item.previsto_devolucao_em.strftime('%d/%m/%Y'),
            timezone.localtime(item.devolvido_em).strftime('%d/%m/%Y %H:%M') if item.devolvido_em else '',
            _status_relatorio(item, hoje)['label'],
        ])
    return response
