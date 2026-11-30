from django.contrib.auth.decorators import login_required
from django.shortcuts import render

def listar_tarefas(request):
    return render(request, 'tarefas/listar_tarefas.html')

@login_required(login_url='login')
def criar_tarefa(request):
    return render(request, 'tarefas/criar_tarefa.html')

@login_required(login_url='login')
def dasshboard(request):
    return render(request, 'tarefas/dasshboard.html')