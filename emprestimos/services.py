from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from acervos.models import Exemplar

from .models import Emprestimo, SolicitacaoEmprestimo


def _carregar_solicitacao_bloqueada(solicitacao_id):
    solicitacao = (
        SolicitacaoEmprestimo.objects.select_for_update()
        .get(pk=solicitacao_id)
    )
    exemplar = Exemplar.objects.select_for_update().get(pk=solicitacao.exemplar_id)
    return solicitacao, exemplar


def _validar_exemplar_sem_conflitos(solicitacao, exemplar):
    if Emprestimo.objects.filter(
        exemplar=exemplar,
        devolvido_em__isnull=True,
    ).exists():
        raise ValidationError('Este exemplar já possui um empréstimo ativo.')

    outra_reserva = SolicitacaoEmprestimo.objects.filter(
        exemplar=exemplar,
        status__in=(
            SolicitacaoEmprestimo.Status.PENDENTE,
            SolicitacaoEmprestimo.Status.APROVADA,
        ),
    ).exclude(pk=solicitacao.pk).exists()
    if outra_reserva:
        raise ValidationError('Este exemplar está reservado por outra solicitação aberta.')


def aprovar_solicitacao(solicitacao_id, responsavel, observacao=''):
    try:
        with transaction.atomic():
            solicitacao, exemplar = _carregar_solicitacao_bloqueada(solicitacao_id)
            if solicitacao.status != SolicitacaoEmprestimo.Status.PENDENTE:
                raise ValidationError('Somente solicitações pendentes podem ser aprovadas.')
            if exemplar.situacao not in (
                Exemplar.Status.DISPONIVEL,
                Exemplar.Status.RESERVADO,
            ):
                raise ValidationError('O exemplar não está disponível para reserva.')

            _validar_exemplar_sem_conflitos(solicitacao, exemplar)
            solicitacao.status = SolicitacaoEmprestimo.Status.APROVADA
            solicitacao.decidido_em = timezone.now()
            solicitacao.decidido_por = responsavel
            solicitacao.observacao_decisao = observacao.strip()
            solicitacao.full_clean()
            solicitacao.save(update_fields=(
                'status', 'decidido_em', 'decidido_por', 'observacao_decisao',
            ))

            exemplar.situacao = Exemplar.Status.RESERVADO
            exemplar.save(update_fields=('situacao',))
            return solicitacao
    except IntegrityError as error:
        raise ValidationError(
            'A solicitação não pôde ser aprovada porque o exemplar foi reservado em outra operação.'
        ) from error


def recusar_solicitacao(solicitacao_id, responsavel, observacao=''):
    try:
        with transaction.atomic():
            solicitacao, exemplar = _carregar_solicitacao_bloqueada(solicitacao_id)
            if solicitacao.status != SolicitacaoEmprestimo.Status.PENDENTE:
                raise ValidationError('Somente solicitações pendentes podem ser recusadas.')

            solicitacao.status = SolicitacaoEmprestimo.Status.RECUSADA
            solicitacao.decidido_em = timezone.now()
            solicitacao.decidido_por = responsavel
            solicitacao.observacao_decisao = observacao.strip()
            solicitacao.full_clean()
            solicitacao.save(update_fields=(
                'status', 'decidido_em', 'decidido_por', 'observacao_decisao',
            ))

            outra_reserva = SolicitacaoEmprestimo.objects.filter(
                exemplar=exemplar,
                status__in=(
                    SolicitacaoEmprestimo.Status.PENDENTE,
                    SolicitacaoEmprestimo.Status.APROVADA,
                ),
            ).exclude(pk=solicitacao.pk).exists()
            emprestimo_ativo = Emprestimo.objects.filter(
                exemplar=exemplar,
                devolvido_em__isnull=True,
            ).exists()
            if (
                exemplar.situacao == Exemplar.Status.RESERVADO
                and not outra_reserva
                and not emprestimo_ativo
            ):
                exemplar.situacao = Exemplar.Status.DISPONIVEL
                exemplar.save(update_fields=('situacao',))
            return solicitacao
    except IntegrityError as error:
        raise ValidationError('A solicitação não pôde ser recusada devido a um conflito de integridade.') from error


def confirmar_retirada(solicitacao_id, responsavel, previsto_devolucao_em):
    try:
        with transaction.atomic():
            solicitacao, exemplar = _carregar_solicitacao_bloqueada(solicitacao_id)
            if solicitacao.status != SolicitacaoEmprestimo.Status.APROVADA:
                raise ValidationError('A retirada exige uma solicitação aprovada e ainda não retirada.')
            if exemplar.situacao != Exemplar.Status.RESERVADO:
                raise ValidationError('O exemplar não está reservado para esta solicitação.')
            _validar_exemplar_sem_conflitos(solicitacao, exemplar)

            emprestimo = Emprestimo(
                solicitacao=solicitacao,
                exemplar=exemplar,
                retirado_em=timezone.now(),
                retirado_por=responsavel,
                previsto_devolucao_em=previsto_devolucao_em,
            )
            emprestimo.full_clean()
            emprestimo.save()

            solicitacao.status = SolicitacaoEmprestimo.Status.RETIRADA
            solicitacao.full_clean()
            solicitacao.save(update_fields=('status',))

            exemplar.situacao = Exemplar.Status.EMPRESTADO
            exemplar.save(update_fields=('situacao',))
            return emprestimo
    except IntegrityError as error:
        raise ValidationError(
            'A retirada não pôde ser registrada porque houve um conflito de empréstimo ou reserva.'
        ) from error
