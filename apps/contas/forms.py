from django import forms
from django.contrib.auth import password_validation
from django.contrib.auth.forms import AuthenticationForm

from .models import Usuario


class EntrarForm(AuthenticationForm):
    username = forms.EmailField(label="E-mail", widget=forms.EmailInput(attrs={"autofocus": True}))
    password = forms.CharField(label="Senha", strip=False, widget=forms.PasswordInput)

    def clean_username(self):
        return self.cleaned_data["username"].lower()


class CadastroForm(forms.Form):
    empresa = forms.CharField(label="Nome da sua fábrica", max_length=120)
    nome = forms.CharField(label="Seu nome", max_length=120)
    email = forms.EmailField(label="E-mail")
    senha = forms.CharField(label="Senha", strip=False, widget=forms.PasswordInput)
    senha2 = forms.CharField(label="Repita a senha", strip=False, widget=forms.PasswordInput)

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if Usuario.objects.filter(email=email).exists():
            raise forms.ValidationError("Este e-mail já está cadastrado.")
        return email

    def clean(self):
        dados = super().clean()
        if dados.get("senha") and dados["senha"] != dados.get("senha2"):
            self.add_error("senha2", "As senhas não conferem.")
        elif dados.get("senha"):
            password_validation.validate_password(dados["senha"])
        return dados
