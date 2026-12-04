from django.urls import path
from usuarios.views import area_aluno

from . import views


urlpatterns = [
    path('area/', area_aluno, name='aluno_area'),
    path('', views.lista_alunos, name='alunos_lista'),
    path('novo/', views.aluno_cadastrar, name='aluno_cadastrar'),
    path('<int:pk>/', views.aluno_detalhe, name='aluno_detalhe'),
    path('<int:pk>/editar/', views.aluno_editar, name='aluno_editar'),
]
