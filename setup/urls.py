from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('acervos/', include('acervos.urls')),
    path('alunos/', include('alunos.urls')),
    path('emprestimos/', include('emprestimos.urls')),
    path('usuarios/', include('usuarios.urls')),
    # Página inicial: login do app usuarios
    path('', include('usuarios.urls')),
]
