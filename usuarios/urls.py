from django.contrib.auth.views import LogoutView
from django.urls import path
from alunos import views as alunos_views
from . import views

urlpatterns = [
    path('', views.login, name='login'),
    path('cadastro/aluno/', alunos_views.aluno_autocadastro, name='aluno_autocadastro'),
    path('recuperar-senha/', views.recuperar_senha, name='recuperar_senha'),
    path('recuperar-senha/codigo/', views.recuperar_senha_codigo, name='recuperacao_codigo'),
    path('recuperar-senha/nova/', views.recuperar_senha_nova, name='recuperacao_nova_senha'),
    path('logout/', LogoutView.as_view(next_page='login'), name='logout'),
]
