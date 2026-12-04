import re

from django import forms
from django.contrib.auth.forms import SetPasswordForm


class IdentificadorEmailForm(forms.Form):
    email = forms.EmailField(label='E-mail cadastrado', max_length=254)


class CodigoRecuperacaoForm(forms.Form):
    codigo = forms.CharField(
        label='Código de seis dígitos',
        min_length=6,
        max_length=6,
        strip=True,
        widget=forms.TextInput(attrs={
            'inputmode': 'numeric',
            'autocomplete': 'one-time-code',
            'pattern': '[0-9]{6}',
        }),
    )

    def clean_codigo(self):
        codigo = self.cleaned_data['codigo']
        if not re.fullmatch(r'\d{6}', codigo):
            raise forms.ValidationError('Informe os seis números recebidos.')
        return codigo


class NovaSenhaForm(SetPasswordForm):
    new_password1 = forms.CharField(
        label='Nova senha',
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}),
    )
    new_password2 = forms.CharField(
        label='Confirme a nova senha',
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}),
    )
