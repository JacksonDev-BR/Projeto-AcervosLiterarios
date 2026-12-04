from django.contrib import admin

from .models import Exemplar, Livro


@admin.register(Livro)
class LivroAdmin(admin.ModelAdmin):
    list_display = ('titulo', 'autor', 'editora', 'isbn', 'ativo')
    list_filter = ('ativo', 'editora')
    search_fields = ('titulo', 'autor', 'isbn')

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Exemplar)
class ExemplarAdmin(admin.ModelAdmin):
    list_display = ('qr_id', 'livro', 'situacao')
    list_filter = ('situacao',)
    search_fields = ('qr_id', 'livro__titulo', 'livro__isbn')
    readonly_fields = ('livro', 'qr_id', 'situacao')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
