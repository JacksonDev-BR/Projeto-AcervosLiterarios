from django.urls import path

from . import views


urlpatterns = [
    path('', views.lista_alunos, name='alunos_lista'),
    path('novo/', views.aluno_cadastrar, name='aluno_cadastrar'),
    path('<int:pk>/', views.aluno_detalhe, name='aluno_detalhe'),
    path('<int:pk>/editar/', views.aluno_editar, name='aluno_editar'),
]
