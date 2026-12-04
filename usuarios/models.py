from django.conf import settings
from django.db import models


class PasswordRecoveryChallenge(models.Model):
    """Armazena apenas hashes e controle de uso de desafios de recuperação."""

    email_digest = models.CharField(max_length=64, unique=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='password_recovery_challenges',
    )
    code_digest = models.CharField(max_length=64, blank=True)
    created_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    attempt_count = models.PositiveSmallIntegerField(default=0)
    used_at = models.DateTimeField(null=True, blank=True)
    window_started_at = models.DateTimeField(null=True, blank=True)
    request_count = models.PositiveSmallIntegerField(default=0)

    class Meta:
        indexes = [models.Index(fields=['expires_at'], name='usr_recovery_exp_idx')]
        constraints = [
            models.CheckConstraint(condition=models.Q(attempt_count__lte=5), name='usr_recovery_attempts_chk'),
            models.CheckConstraint(condition=models.Q(request_count__lte=5), name='usr_recovery_requests_chk'),
        ]

    def __str__(self):
        return f'Desafio de recuperação #{self.pk}'
