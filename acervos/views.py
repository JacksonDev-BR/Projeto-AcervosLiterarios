from django.contrib.auth.decorators import login_required
from django.shortcuts import render

def listar_tarefas(request):
    # O Django procura por: tarefas/templates/tarefas/listar_tarefas.html
    return render(request, 'tarefas/listar_tarefas.html')

@login_required(login_url='login')
def dasshboard(request):
    # O Django procura por: tarefas/templates/tarefas/dasshboard.html
    return render(request, 'tarefas/dasshboard.html')