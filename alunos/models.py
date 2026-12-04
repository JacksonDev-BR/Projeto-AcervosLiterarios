from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.db.models import Q
from django.db.models.functions import Lower


class Aluno(models.Model):
    """Dados escolares vinculados a uma conta nativa do Django."""

    id = models.BigAutoField(primary_key=True)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='aluno',
        verbose_name='conta de usuário',
    )
    nome = models.CharField(max_length=150)
    matricula = models.CharField(max_length=30, unique=True)
    email_institucional = models.EmailField()
    turma = models.CharField(max_length=50, blank=True, default='')
    turno = models.CharField(
        max_length=12,
        choices=(
            ('matutino', 'Matutino'),
            ('vespertino', 'Vespertino'),
            ('noturno', 'Noturno'),
            ('integral', 'Integral'),
        ),
        blank=True,
        default='',
    )

    class Meta:
        verbose_name = 'aluno'
        verbose_name_plural = 'alunos'
        constraints = [
            models.UniqueConstraint(
                Lower('email_institucional'),
                name='aluno_email_ci_uniq',
            ),
        ]
        ordering = ['nome', 'matricula']

    def _normalizar_email(self):
        if self.email_institucional:
            self.email_institucional = self.email_institucional.strip().lower()

    def clean_fields(self, exclude=None):
        # Normaliza antes da validação do EmailField e das constraints.
        self._normalizar_email()
        super().clean_fields(exclude=exclude)

    def clean(self):
        super().clean()
        self._normalizar_email()
        if not self.email_institucional or not self.user_id:
            return

        User = get_user_model()
        email_em_uso = User._default_manager.filter(
            email__iexact=self.email_institucional,
        ).exclude(pk=self.user_id).exists()
        if email_em_uso:
            raise ValidationError({
                'email_institucional': 'Este e-mail já está associado a outra conta.'
            })

    def save(self, *args, **kwargs):
        self._normalizar_email()
        update_fields = kwargs.get('update_fields')
        sincronizar_email = (
            update_fields is None or 'email_institucional' in update_fields
        )

        with transaction.atomic():
            user = None
            if self.user_id and sincronizar_email:
                User = get_user_model()
                user = User._default_manager.get(pk=self.user_id)
                email_em_uso = User._default_manager.filter(
                    email__iexact=self.email_institucional,
                ).exclude(pk=self.user_id).exists()
                if email_em_uso:
                    raise ValidationError({
                        'email_institucional': 'Este e-mail já está associado a outra conta.'
                    })

            resultado = super().save(*args, **kwargs)

            if user is not None and user.email != self.email_institucional:
                user.email = self.email_institucional
                user.save(update_fields=['email'])

            return resultado

    def __str__(self):
        return f'{self.nome} ({self.matricula})'
