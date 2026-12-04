from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils import timezone

from alunos.models import Aluno
from acervos.models import Exemplar


class SolicitacaoEmprestimo(models.Model):
    class Status(models.TextChoices):
        PENDENTE = 'pendente', 'Pendente'
        APROVADA = 'aprovada', 'Aprovada'
        RECUSADA = 'recusada', 'Recusada'
        CANCELADA = 'cancelada', 'Cancelada'
        RETIRADA = 'retirada', 'Retirada'

    id = models.BigAutoField(primary_key=True)
    aluno = models.ForeignKey(
        Aluno,
        on_delete=models.PROTECT,
        related_name='solicitacoes_emprestimo',
    )
    exemplar = models.ForeignKey(
        Exemplar,
        on_delete=models.PROTECT,
        related_name='solicitacoes_emprestimo',
    )
    status = models.CharField(
        max_length=12,
        choices=Status.choices,
        default=Status.PENDENTE,
    )
    solicitado_em = models.DateTimeField(auto_now_add=True)
    decidido_em = models.DateTimeField(null=True, blank=True)
    decidido_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='solicitacoes_emprestimo_decididas',
    )
    observacao_decisao = models.TextField(blank=True)

    class Meta:
        verbose_name = 'solicitação de empréstimo'
        verbose_name_plural = 'solicitações de empréstimo'
        ordering = ['-solicitado_em']
        constraints = [
            models.CheckConstraint(
                condition=Q(status__in=[
                    'pendente', 'aprovada', 'recusada', 'cancelada', 'retirada',
                ]),
                name='sol_emp_status_valid_chk',
            ),
            models.UniqueConstraint(
                fields=['exemplar'],
                condition=Q(status__in=['pendente', 'aprovada']),
                name='sol_emp_reserva_exemplar_uniq',
            ),
            models.CheckConstraint(
                condition=(
                    Q(decidido_em__isnull=True, decidido_por__isnull=True)
                    | Q(decidido_em__isnull=False, decidido_por__isnull=False)
                ),
                name='sol_emp_decisao_par_chk',
            ),
        ]

    def clean(self):
        super().clean()
        decisao_preenchida = self.decidido_em is not None and self.decidido_por_id is not None
        decisao_ausente = self.decidido_em is None and self.decidido_por_id is None

        if self.status == self.Status.PENDENTE and not decisao_ausente:
            raise ValidationError('Uma solicitação pendente não pode ter decisão registrada.')
        if self.status in (self.Status.APROVADA, self.Status.RECUSADA, self.Status.RETIRADA) and not decisao_preenchida:
            raise ValidationError('Este status exige data e responsável pela decisão.')

        if self.status == self.Status.RETIRADA and self.pk:
            if not Emprestimo.objects.filter(
                solicitacao_id=self.pk,
                exemplar_id=self.exemplar_id,
            ).exists():
                raise ValidationError({'status': 'A retirada exige um empréstimo efetivado.'})

    def __str__(self):
        return f'Solicitação #{self.pk or "nova"} — {self.get_status_display()}'


class Emprestimo(models.Model):
    """Empréstimo criado somente quando a retirada física é registrada."""

    id = models.BigAutoField(primary_key=True)
    solicitacao = models.OneToOneField(
        SolicitacaoEmprestimo,
        on_delete=models.PROTECT,
        related_name='emprestimo',
    )
    # Campo direto necessário para impor unicidade entre empréstimos ativos por exemplar.
    exemplar = models.ForeignKey(
        Exemplar,
        on_delete=models.PROTECT,
        related_name='emprestimos',
    )
    retirado_em = models.DateTimeField()
    previsto_devolucao_em = models.DateField()
    devolvido_em = models.DateTimeField(null=True, blank=True)
    retirado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='emprestimos_retirados',
    )
    recebido_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='devolucoes_recebidas',
    )

    class Meta:
        verbose_name = 'empréstimo'
        verbose_name_plural = 'empréstimos'
        ordering = ['-retirado_em']
        constraints = [
            models.UniqueConstraint(
                fields=['exemplar'],
                condition=Q(devolvido_em__isnull=True),
                name='emp_exemplar_ativo_uniq',
            ),
            models.CheckConstraint(
                condition=(
                    Q(devolvido_em__isnull=True, recebido_por__isnull=True)
                    | Q(devolvido_em__isnull=False, recebido_por__isnull=False)
                ),
                name='emprestimo_devolucao_par_chk',
            ),
        ]

    def clean(self):
        super().clean()
        errors = {}

        if self._state.adding and not self.retirado_por_id:
            errors['retirado_por'] = 'Informe o usuário que confirmou a retirada física.'

        if self.solicitacao_id and self.exemplar_id:
            solicitacao = self.solicitacao
            if solicitacao.exemplar_id != self.exemplar_id:
                errors['exemplar'] = 'O exemplar deve ser o mesmo da solicitação aprovada.'
            if solicitacao.status not in (
                SolicitacaoEmprestimo.Status.APROVADA,
                SolicitacaoEmprestimo.Status.RETIRADA,
            ):
                errors['solicitacao'] = 'O empréstimo exige uma solicitação aprovada.'
            if not solicitacao.decidido_em or not solicitacao.decidido_por_id:
                errors['solicitacao'] = 'A solicitação precisa ter uma decisão registrada.'

        if self.retirado_em and self.previsto_devolucao_em:
            if self.previsto_devolucao_em < timezone.localdate(self.retirado_em):
                errors['previsto_devolucao_em'] = 'O prazo não pode anteceder a retirada.'

        if (self.devolvido_em is None) != (self.recebido_por_id is None):
            errors['devolvido_em'] = 'Data e responsável pela devolução devem ser preenchidos juntos.'

        if errors:
            raise ValidationError(errors)

    @property
    def esta_ativo(self):
        return self.devolvido_em is None

    @property
    def esta_em_atraso(self):
        return self.esta_ativo and self.previsto_devolucao_em < timezone.localdate()

    def __str__(self):
        return f'Empréstimo #{self.pk or "novo"}'


class SolicitacaoDevolucao(models.Model):
    class Status(models.TextChoices):
        PENDENTE = 'pendente', 'Pendente'
        CANCELADA = 'cancelada', 'Cancelada'
        ATENDIDA = 'atendida', 'Atendida'

    id = models.BigAutoField(primary_key=True)
    emprestimo = models.ForeignKey(
        Emprestimo,
        on_delete=models.PROTECT,
        related_name='solicitacoes_devolucao',
    )
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.PENDENTE,
    )
    solicitado_em = models.DateTimeField(auto_now_add=True)
    cancelado_em = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = 'solicitação de devolução'
        verbose_name_plural = 'solicitações de devolução'
        ordering = ['-solicitado_em']
        constraints = [
            models.CheckConstraint(
                condition=Q(status__in=['pendente', 'cancelada', 'atendida']),
                name='sol_dev_status_valid_chk',
            ),
            models.UniqueConstraint(
                fields=['emprestimo'],
                condition=Q(status='pendente'),
                name='soldev_emp_pend_uniq',
            ),
            models.CheckConstraint(
                condition=(
                    Q(status='cancelada', cancelado_em__isnull=False)
                    | Q(status__in=['pendente', 'atendida'], cancelado_em__isnull=True)
                ),
                name='sol_dev_cancelamento_chk',
            ),
        ]

    def clean(self):
        super().clean()
        if not self.emprestimo_id:
            return

        emprestimo = self.emprestimo
        solicitacao = emprestimo.solicitacao
        if solicitacao.exemplar_id != emprestimo.exemplar_id:
            raise ValidationError({
                'emprestimo': 'A solicitação e o empréstimo devem referenciar o mesmo exemplar.'
            })
        if solicitacao.status != SolicitacaoEmprestimo.Status.RETIRADA:
            raise ValidationError({
                'emprestimo': 'A devolução deve pertencer a uma solicitação efetivada.'
            })

        devolvido = emprestimo.devolvido_em is not None
        if self.status == self.Status.PENDENTE and devolvido:
            raise ValidationError({'status': 'Não é possível manter pendente um empréstimo já devolvido.'})
        if self.status == self.Status.ATENDIDA and not devolvido:
            raise ValidationError({'status': 'A solicitação só pode ser atendida após a confirmação física.'})

    def __str__(self):
        return f'Solicitação de devolução #{self.pk or "nova"} — {self.get_status_display()}'
