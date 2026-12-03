from django.contrib.auth import authenticate, login as auth_login
from django.contrib.auth.models import User
from django.shortcuts import redirect, render

from alunos.models import Aluno

def login(request):
    if request.user.is_authenticated:
        return redirect('dasshboard')

    login_error = False
    identifier = ''

    if request.method == 'POST':
        identifier = request.POST.get('identifier', '').strip()
        password = request.POST.get('password', '')
        username = identifier

        if '@' in identifier:
            user = User.objects.filter(email__iexact=identifier).only('username').first()
            if user is None:
                user = User.objects.filter(
                    aluno__email_institucional__iexact=identifier,
                ).only('username').first()
            if user:
                username = user.username

        user = authenticate(request, username=username, password=password)
        if user is not None:
            auth_login(request, user)
            return redirect('dasshboard')

        login_error = True

    return render(request, 'tarefas/login.html', {
        'login_error': login_error,
        'identifier': identifier,
    })
