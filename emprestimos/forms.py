from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone

from acervos.models import Livro
from alunos.models import Aluno


class ObservacaoDecisaoForm(forms.Form):
    observacao = forms.CharField(
        label='Observação',
        required=False,
        widget=forms.Textarea(attrs={
            'rows': 3,
            'placeholder': 'Informe o motivo da recusa ou uma observação para o aluno.',
        }),
    )


class ConfirmarRetiradaForm(forms.Form):
    previsto_devolucao_em = forms.DateField(
        label='Data prevista de devolução',
        widget=forms.DateInput(attrs={'type': 'date'}),
    )

    def clean_previsto_devolucao_em(self):
        data_prevista = self.cleaned_data['previsto_devolucao_em']
        if data_prevista < timezone.localdate():
            raise ValidationError('A data prevista de devolução não pode estar no passado.')
        return data_prevista


class RelatorioEmprestimosFiltroForm(forms.Form):
    retirada_inicio = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}))
    retirada_fim = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}))
    devolucao_inicio = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}))
    devolucao_fim = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}))
    livro = forms.ModelChoiceField(queryset=Livro.objects.none(), required=False)
    aluno = forms.ModelChoiceField(queryset=Aluno.objects.none(), required=False)
    situacao = forms.ChoiceField(
        required=False,
        choices=(
            ('', 'Todas as situações'),
            ('andamento', 'Em andamento'),
            ('proximo', 'Próximo do vencimento'),
            ('atrasado', 'Em atraso'),
            ('devolvido', 'Devolvido'),
        ),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['livro'].queryset = Livro.objects.order_by('titulo')
        self.fields['livro'].empty_label = 'Todos os livros'
        self.fields['aluno'].queryset = Aluno.objects.order_by('nome')
        self.fields['aluno'].empty_label = 'Todos os alunos'
        for name in ('livro', 'aluno', 'situacao'):
            self.fields[name].widget.attrs['class'] = 'report-select'

    def clean(self):
        cleaned = super().clean()
        for inicio, fim in (
            ('retirada_inicio', 'retirada_fim'),
            ('devolucao_inicio', 'devolucao_fim'),
        ):
            if cleaned.get(inicio) and cleaned.get(fim) and cleaned[inicio] > cleaned[fim]:
                self.add_error(fim, 'A data final deve ser igual ou posterior à data inicial.')
        return cleaned
