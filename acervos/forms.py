from django import forms

from .models import Livro


class LivroForm(forms.ModelForm):
    class Meta:
        model = Livro
        fields = (
            'titulo',
            'autor',
            'editora',
            'isbn',
            'ano_publicacao',
            'sinopse',
            'ativo',
        )
        widgets = {
            'titulo': forms.TextInput(attrs={'placeholder': 'Título do livro'}),
            'autor': forms.TextInput(attrs={'placeholder': 'Nome do autor'}),
            'editora': forms.TextInput(attrs={'placeholder': 'Editora'}),
            'isbn': forms.TextInput(attrs={'placeholder': 'ISBN'}),
            'ano_publicacao': forms.NumberInput(attrs={'min': 1, 'placeholder': 'Ano'}),
            'sinopse': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Sinopse (opcional)'}),
        }


class CadastroLivroForm(LivroForm):
    quantidade_exemplares = forms.IntegerField(
        label='Quantidade de exemplares físicos',
        min_value=1,
        initial=1,
        help_text='Cada unidade receberá um identificador QR exclusivo.',
    )
