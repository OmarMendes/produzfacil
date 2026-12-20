from django.contrib.auth import login
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect, render

from apps.empresas.contexto import SESSAO_EMPRESA, definir_contexto
from apps.empresas.servicos import criar_empresa

from .forms import CadastroForm, EntrarForm
from .models import Usuario


class Entrar(LoginView):
    template_name = "contas/entrar.html"
    authentication_form = EntrarForm
    redirect_authenticated_user = True


def cadastro(request):
    if request.user.is_authenticated:
        return redirect("painel")
    form = CadastroForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        usuario = Usuario.objects.create_user(d["email"], d["senha"], nome=d["nome"])
        definir_contexto(usuario.pk, None)
        empresa_id = criar_empresa(usuario.pk, d["empresa"])
        login(request, usuario, backend="django.contrib.auth.backends.ModelBackend")
        request.session[SESSAO_EMPRESA] = empresa_id
        definir_contexto(usuario.pk, empresa_id)
        return redirect("painel")
    return render(request, "contas/cadastro.html", {"form": form})
