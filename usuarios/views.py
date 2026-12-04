from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login as auth_login, logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache

from alunos.models import Aluno

from .forms import CodigoRecuperacaoForm, IdentificadorEmailForm, NovaSenhaForm
from .services import (
    digest_recovery_value,
    invalidar_codigos_usuario,
    solicitar_codigo_recuperacao,
    validar_codigo_recuperacao,
)


RECOVERY_EMAIL_SESSION = 'pnld_recovery_email_digest'
RECOVERY_USER_SESSION = 'pnld_recovery_user_id'
RECOVERY_EXPIRY_SESSION = 'pnld_recovery_expiry'


def _destino_usuario(user):
    if user.is_staff:
        return 'dasshboard'
    if Aluno.objects.filter(user_id=user.pk).exists():
        return 'aluno_area'
    return None


def _resolver_conta(perfil, identificador):
    User = get_user_model()
    texto = (identificador or '').strip()
    if not texto:
        return None

    if perfil == 'aluno':
        aluno = Aluno.objects.select_related('user').filter(matricula__iexact=texto).first()
        if aluno:
            return aluno.user
        if '@' in texto:
            contas = list(User._default_manager.filter(
                Q(email__iexact=texto) | Q(aluno__email_institucional__iexact=texto),
                aluno__isnull=False,
            ).distinct()[:2])
            return contas[0] if len(contas) == 1 else None
        aluno = Aluno.objects.select_related('user').filter(
            user__username__iexact=texto,
        ).first()
        return aluno.user if aluno else None

    if perfil == 'professor':
        if '@' in texto:
            contas = list(User._default_manager.filter(email__iexact=texto)[:2])
            return contas[0] if len(contas) == 1 else None
        contas = list(User._default_manager.filter(username__iexact=texto)[:2])
        return contas[0] if len(contas) == 1 else None
    return None


@never_cache
def login(request):
    if request.user.is_authenticated:
        destino = _destino_usuario(request.user)
        if destino:
            return redirect(destino)

    login_error = False
    identifier = ''
    perfil = request.POST.get('perfil', 'aluno') if request.method == 'POST' else request.GET.get('perfil', 'aluno')
    if perfil not in ('aluno', 'professor'):
        perfil = 'aluno'

    if request.method == 'POST':
        identifier = request.POST.get('identifier', '').strip()
        password = request.POST.get('password', '')
        conta = _resolver_conta(perfil, identifier)
        user = authenticate(
            request,
            username=conta.get_username() if conta else identifier,
            password=password,
        )
        destino = _destino_usuario(user) if user else None
        perfil_permitido = (
            user is not None
            and ((perfil == 'professor' and user.is_staff)
                 or (perfil == 'aluno' and not user.is_staff and destino == 'aluno_area'))
        )
        if perfil_permitido:
            auth_login(request, user)
            if request.POST.get('remember'):
                request.session.set_expiry(60 * 60 * 24 * 14)
            else:
                request.session.set_expiry(0)
            return redirect(destino)
        login_error = True

    console_email = 'console' in settings.EMAIL_BACKEND
    return render(request, 'tarefas/login.html', {
        'login_error': login_error,
        'identifier': identifier,
        'perfil': perfil,
        'console_email': console_email,
    })


@never_cache
def recuperar_senha(request):
    form = IdentificadorEmailForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        email = form.cleaned_data['email'].strip().lower()
        email_digest = digest_recovery_value('email', email)
        solicitar_codigo_recuperacao(email)
        request.session.pop(RECOVERY_USER_SESSION, None)
        request.session.pop(RECOVERY_EXPIRY_SESSION, None)
        request.session[RECOVERY_EMAIL_SESSION] = email_digest
        messages.info(
            request,
            'Se houver uma conta ativa com esse e-mail, enviaremos um código de recuperação. '
            'Confira também o prazo e a caixa de spam.',
        )
        return redirect('recuperacao_codigo')
    return render(request, 'usuarios/recuperacao.html', {
        'etapa': 'email', 'form': form,
        'console_email': 'console' in settings.EMAIL_BACKEND,
    })


@never_cache
def recuperar_senha_codigo(request):
    form = CodigoRecuperacaoForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        email_digest = request.session.get(RECOVERY_EMAIL_SESSION)
        user_id = validar_codigo_recuperacao(email_digest, form.cleaned_data['codigo']) if email_digest else None
        if user_id:
            request.session.pop(RECOVERY_EMAIL_SESSION, None)
            request.session[RECOVERY_USER_SESSION] = user_id
            request.session[RECOVERY_EXPIRY_SESSION] = int((timezone.now() + timedelta(minutes=10)).timestamp())
            return redirect('recuperacao_nova_senha')
        form.add_error(None, 'Código inválido, expirado ou já utilizado. Solicite outro código e tente novamente.')
    return render(request, 'usuarios/recuperacao.html', {
        'etapa': 'codigo', 'form': form,
        'console_email': 'console' in settings.EMAIL_BACKEND,
    })


def _usuario_recuperacao(request):
    user_id = request.session.get(RECOVERY_USER_SESSION)
    expira = request.session.get(RECOVERY_EXPIRY_SESSION)
    if not user_id or not expira or timezone.now().timestamp() >= expira:
        request.session.pop(RECOVERY_USER_SESSION, None)
        request.session.pop(RECOVERY_EXPIRY_SESSION, None)
        return None
    User = get_user_model()
    return User._default_manager.filter(pk=user_id, is_active=True).first()


@never_cache
def recuperar_senha_nova(request):
    user = _usuario_recuperacao(request)
    if user is None:
        messages.error(request, 'A etapa de recuperação expirou. Solicite um novo código.')
        return redirect('recuperar_senha')

    form = NovaSenhaForm(user, request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            form.save()
            invalidar_codigos_usuario(user)
        request.session.pop(RECOVERY_USER_SESSION, None)
        request.session.pop(RECOVERY_EXPIRY_SESSION, None)
        messages.success(request, 'Senha atualizada. Entre com sua nova senha.')
        return redirect('login')
    return render(request, 'usuarios/recuperacao.html', {
        'etapa': 'nova_senha', 'form': form,
    })


@login_required(login_url='login')
@never_cache
def area_aluno(request):
    if request.user.is_staff:
        return redirect('dasshboard')
    try:
        aluno = request.user.aluno
    except Aluno.DoesNotExist:
        auth_logout(request)
        messages.error(
            request,
            'Esta conta não está vinculada a um perfil de aluno. Faça o cadastro de aluno ou entre com uma conta vinculada.',
        )
        return redirect('login')
    return render(request, 'usuarios/area_aluno.html', {'aluno': aluno})
