from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from .models import Aluno


class AlunoCadastroForm(forms.ModelForm):
    senha_inicial = forms.CharField(
        label='Senha inicial do aluno',
        strip=False,
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}),
        help_text='O aluno poderá alterar a senha depois de entrar no sistema.',
    )
    confirmar_senha = forms.CharField(
        label='Confirme a senha inicial',
        strip=False,
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}),
    )

    class Meta:
        model = Aluno
        fields = ('nome', 'matricula', 'email_institucional', 'turma', 'turno')

    def clean_matricula(self):
        matricula = self.cleaned_data['matricula'].strip()
        User = get_user_model()
        if User._default_manager.filter(username__iexact=matricula).exists():
            raise ValidationError(
                'Já existe uma conta com esta matrícula. Nenhuma conta existente foi alterada.'
            )
        return matricula

    def clean_email_institucional(self):
        email = self.cleaned_data['email_institucional'].strip().lower()
        User = get_user_model()
        if User._default_manager.filter(email__iexact=email).exists():
            raise ValidationError(
                'Este e-mail já está associado a uma conta existente.'
            )
        return email

    def clean(self):
        cleaned_data = super().clean()
        senha = cleaned_data.get('senha_inicial')
        confirmacao = cleaned_data.get('confirmar_senha')
        if senha and confirmacao and senha != confirmacao:
            self.add_error('confirmar_senha', 'As senhas informadas não coincidem.')

        if senha:
            User = get_user_model()
            nome = cleaned_data.get('nome', '').strip().split(maxsplit=1)
            usuario_candidato = User(
                username=cleaned_data.get('matricula', ''),
                email=cleaned_data.get('email_institucional', ''),
                first_name=nome[0] if nome else '',
                last_name=nome[1] if len(nome) > 1 else '',
            )
            try:
                validate_password(senha, user=usuario_candidato)
            except ValidationError as error:
                self.add_error('senha_inicial', error)
        return cleaned_data


class AlunoEdicaoForm(forms.ModelForm):
    conta_ativa = forms.BooleanField(
        label='Conta ativa',
        required=False,
        help_text='Contas inativas não conseguem entrar no sistema; o histórico é preservado.',
    )

    class Meta:
        model = Aluno
        fields = ('nome', 'matricula', 'email_institucional', 'turma', 'turno')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields['conta_ativa'].initial = self.instance.user.is_active

    def clean_matricula(self):
        matricula = self.cleaned_data['matricula'].strip()
        User = get_user_model()
        if User._default_manager.filter(username=matricula).exclude(
            pk=self.instance.user_id,
        ).exists():
            raise ValidationError('Esta matrícula já pertence a outra conta de usuário.')
        return matricula

    def clean_email_institucional(self):
        email = self.cleaned_data['email_institucional'].strip().lower()
        User = get_user_model()
        if User._default_manager.filter(email__iexact=email).exclude(
            pk=self.instance.user_id,
        ).exists():
            raise ValidationError('Este e-mail já está associado a outra conta.')
        return email


class AlunoCadastroPublicoForm(forms.Form):
    nome = forms.CharField(label='Nome completo', max_length=150)
    matricula = forms.CharField(label='Matrícula', max_length=30, strip=True)
    email_institucional = forms.EmailField(label='E-mail institucional')
    turma = forms.CharField(label='Turma', max_length=50, strip=True)
    turno = forms.ChoiceField(label='Turno', choices=Aluno._meta.get_field('turno').choices)
    senha = forms.CharField(label='Senha', strip=False, widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}))
    confirmar_senha = forms.CharField(label='Confirme a senha', strip=False, widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}))

    def clean_nome(self):
        return ' '.join(self.cleaned_data['nome'].split())

    def clean_matricula(self):
        matricula = self.cleaned_data['matricula'].strip()
        User = get_user_model()
        if Aluno.objects.filter(matricula__iexact=matricula).exists() or User._default_manager.filter(username__iexact=matricula).exists():
            raise ValidationError('Esta matrícula já está cadastrada.')
        return matricula

    def clean_email_institucional(self):
        email = self.cleaned_data['email_institucional'].strip().lower()
        User = get_user_model()
        if Aluno.objects.filter(email_institucional__iexact=email).exists() or User._default_manager.filter(email__iexact=email).exists():
            raise ValidationError('Este e-mail já está cadastrado.')
        return email

    def clean(self):
        cleaned = super().clean()
        senha = cleaned.get('senha')
        confirmacao = cleaned.get('confirmar_senha')
        if senha and confirmacao and senha != confirmacao:
            self.add_error('confirmar_senha', 'As senhas informadas não coincidem.')
        if senha and not self.errors.get('senha'):
            User = get_user_model()
            nome = cleaned.get('nome', '').split(maxsplit=1)
            candidato = User(
                username=cleaned.get('matricula', ''),
                email=cleaned.get('email_institucional', ''),
                first_name=nome[0] if nome else '',
                last_name=nome[1] if len(nome) > 1 else '',
            )
            try:
                validate_password(senha, user=candidato)
            except ValidationError as error:
                self.add_error('senha', error)
        return cleaned
