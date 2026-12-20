from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import redirect, render

from .contexto import SESSAO_EMPRESA
from .decorators import empresa_required


@empresa_required
def painel(request):
    return render(request, "empresas/painel.html")


@login_required
def selecionar(request):
    if request.method == "POST":
        return _trocar(request)
    return render(request, "empresas/selecionar.html")


def _trocar(request):
    try:
        escolhido = int(request.POST.get("empresa", ""))
    except ValueError:
        raise Http404
    if not any(v.empresa_id == escolhido for v in request.vinculos):
        raise Http404  # não é sua empresa
    request.session[SESSAO_EMPRESA] = escolhido
    return redirect("painel")
