from django.urls import path
from . import views

urlpatterns = [
    path('', views.listar_tarefas, name='listar_tarefas'),
    path('nova/', views.criar_tarefa, name='criar_tarefa'),
    path('dashboard/', views.dasshboard, name='dasshboard'),
    path('biblioteca/', views.biblioteca, name='biblioteca'),
    path('biblioteca/novo/', views.livro_criar, name='livro_criar'),
    path('biblioteca/<int:pk>/', views.livro_detalhe, name='livro_detalhe'),
    path('biblioteca/<int:pk>/editar/', views.livro_editar, name='livro_editar'),
    path('biblioteca/<int:pk>/qrcodes/', views.livro_imprimir_qrcodes, name='livro_imprimir_qrcodes'),
    path('exemplares/<uuid:qr_id>/qr.png', views.exemplar_qr, name='exemplar_qr'),
    # Compatibilidade com a rota anterior
    path('acervos/nova/', views.dasshboard, name='dasshboard_antigo'),
]
