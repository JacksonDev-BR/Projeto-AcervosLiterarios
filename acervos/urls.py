from django.urls import path
from . import views

urlpatterns = [
    path('', views.listar_tarefas, name='listar_tarefas'),
    path('nova/', views.criar_tarefa, name='criar_tarefa'),
    path('dashboard/', views.dasshboard, name='dasshboard'),
    # Compatibilidade com a rota anterior
    path('acervos/nova/', views.dasshboard, name='dasshboard_antigo'),
]