from django.contrib import admin

from .models import Emprestimo, SolicitacaoDevolucao, SolicitacaoEmprestimo


@admin.register(SolicitacaoEmprestimo)
class SolicitacaoEmprestimoAdmin(admin.ModelAdmin):
    list_display = ('id', 'aluno', 'exemplar', 'status', 'solicitado_em', 'decidido_em')
    list_filter = ('status', 'solicitado_em')
    search_fields = ('aluno__nome', 'aluno__matricula', 'exemplar__qr_id', 'exemplar__livro__titulo')
    readonly_fields = (
        'aluno', 'exemplar', 'status', 'solicitado_em', 'decidido_em',
        'decidido_por', 'observacao_decisao',
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Emprestimo)
class EmprestimoAdmin(admin.ModelAdmin):
    list_display = ('id', 'aluno_nome', 'exemplar', 'retirado_em', 'retirado_por', 'previsto_devolucao_em', 'devolvido_em')
    list_filter = ('retirado_em', 'previsto_devolucao_em', 'devolvido_em')
    search_fields = ('solicitacao__aluno__nome', 'solicitacao__aluno__matricula', 'exemplar__qr_id', 'exemplar__livro__titulo')
    readonly_fields = ('solicitacao', 'exemplar', 'retirado_em', 'retirado_por', 'previsto_devolucao_em', 'devolvido_em', 'recebido_por')

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    @admin.display(description='Aluno')
    def aluno_nome(self, obj):
        return obj.solicitacao.aluno.nome


@admin.register(SolicitacaoDevolucao)
class SolicitacaoDevolucaoAdmin(admin.ModelAdmin):
    list_display = ('id', 'emprestimo', 'status', 'solicitado_em', 'cancelado_em')
    list_filter = ('status', 'solicitado_em')
    search_fields = ('emprestimo__solicitacao__aluno__nome', 'emprestimo__exemplar__livro__titulo')
    readonly_fields = ('emprestimo', 'status', 'solicitado_em', 'cancelado_em')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
