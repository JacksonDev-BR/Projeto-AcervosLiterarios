from django.urls import path

from . import views


urlpatterns = [
    path('relatorios/', views.relatorios_lista, name='relatorios_lista'),
    path('relatorios/exportar.csv', views.relatorios_exportar, name='relatorios_exportar'),
    path('', views.lista_emprestimos, name='emprestimos_lista'),
    path('solicitacoes/<int:pk>/', views.solicitacao_detalhe, name='solicitacao_detalhe'),
    path('solicitacoes/<int:pk>/decidir/', views.solicitacao_decidir, name='solicitacao_decidir'),
    path('solicitacoes/<int:pk>/retirada/', views.retirada_confirmar, name='retirada_confirmar'),
]
