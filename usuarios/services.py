import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.crypto import constant_time_compare, salted_hmac

from .models import PasswordRecoveryChallenge


CODE_LIFETIME = timedelta(minutes=10)
REQUEST_WINDOW = timedelta(hours=1)
REQUEST_COOLDOWN = timedelta(seconds=60)
MAX_REQUESTS_PER_WINDOW = 5
MAX_CODE_ATTEMPTS = 5


def digest_recovery_value(purpose, value):
    return salted_hmac(
        f'usuarios.password_recovery.{purpose}',
        value,
        secret=settings.SECRET_KEY,
        algorithm='sha256',
    ).hexdigest()


def solicitar_codigo_recuperacao(email):
    email_normalizado = (email or '').strip().lower()
    if not email_normalizado:
        return

    email_digest = digest_recovery_value('email', email_normalizado)
    User = get_user_model()
    correspondencias = list(
        User._default_manager.filter(
            email__iexact=email_normalizado,
            is_active=True,
        ).filter(Q(is_staff=True) | Q(aluno__isnull=False)).distinct()[:2]
    )
    user = correspondencias[0] if len(correspondencias) == 1 else None
    agora = timezone.now()

    with transaction.atomic():
        desafio, _created = PasswordRecoveryChallenge.objects.get_or_create(
            email_digest=email_digest,
        )
        inicio_janela = desafio.window_started_at
        quantidade = desafio.request_count
        if inicio_janela is None or agora - inicio_janela >= REQUEST_WINDOW:
            inicio_janela = agora
            quantidade = 0

        cooldown_ativo = (
            desafio.created_at is not None
            and desafio.user_id is not None
            and agora - desafio.created_at < REQUEST_COOLDOWN
        )
        if cooldown_ativo or quantidade >= MAX_REQUESTS_PER_WINDOW:
            return

        desafio.user = user
        desafio.window_started_at = inicio_janela
        desafio.request_count = quantidade + 1
        desafio.created_at = agora
        desafio.attempt_count = 0
        desafio.used_at = None

        if user is not None:
            codigo = f'{secrets.randbelow(1_000_000):06d}'
            desafio.code_digest = digest_recovery_value('code', codigo)
            desafio.expires_at = agora + CODE_LIFETIME
        else:
            codigo = None
            desafio.code_digest = ''
            desafio.expires_at = None
        desafio.save()

    if user is None:
        return

    nome = user.get_full_name().strip() or user.get_username()
    corpo = (
        f'Olá, {nome}.\n\n'
        f'Seu código de recuperação da conta PNLD é: {codigo}\n'
        'Ele é válido por 10 minutos e só pode ser usado uma vez. '
        'Se você não solicitou esta recuperação, ignore esta mensagem.'
    )
    try:
        send_mail(
            subject='Código de recuperação de senha — PNLD',
            message=corpo,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=False,
        )
    except Exception:
        # Não registrar o endereço, o código ou detalhes da mensagem em logs.
        PasswordRecoveryChallenge.objects.filter(email_digest=email_digest).update(
            code_digest='', expires_at=None,
        )


@transaction.atomic
def validar_codigo_recuperacao(email_digest, codigo):
    try:
        desafio = PasswordRecoveryChallenge.objects.select_for_update().select_related('user').get(
            email_digest=email_digest,
        )
    except PasswordRecoveryChallenge.DoesNotExist:
        return None

    agora = timezone.now()
    if (
        not desafio.user_id
        or not desafio.user.is_active
        or not desafio.code_digest
        or not desafio.expires_at
        or desafio.expires_at <= agora
        or desafio.used_at is not None
        or desafio.attempt_count >= MAX_CODE_ATTEMPTS
    ):
        return None

    recebido = digest_recovery_value('code', (codigo or '').strip())
    if not constant_time_compare(recebido, desafio.code_digest):
        desafio.attempt_count += 1
        desafio.save(update_fields=['attempt_count'])
        return None

    user_id = desafio.user_id
    desafio.used_at = agora
    desafio.code_digest = ''
    desafio.save(update_fields=['used_at', 'code_digest'])
    return user_id


def invalidar_codigos_usuario(user):
    PasswordRecoveryChallenge.objects.filter(user=user, used_at__isnull=True).update(
        used_at=timezone.now(), code_digest='',
    )
