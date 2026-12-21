from django.shortcuts import render

from apps.empresas.decorators import empresa_required

from . import servicos


@empresa_required
def simulador(request):
    receitas = servicos.produtos_simulaveis()
    ctx = servicos.calcular(request.GET, receitas) if receitas else {"capacidades": [], "simulacao": None, "opcoes": servicos.Opcoes()}
    q = {r.pk: request.GET.get(f"q_{r.pk}", "") for r in receitas}
    p = {r.pk: request.GET.get(f"p_{r.pk}", "") for r in receitas}
    ctx.update({
        "linhas": [{"r": r, "q": q[r.pk], "p": p[r.pk]} for r in receitas],
        "querystring": request.GET.urlencode(),
        "sem_receitas": not receitas,
    })
    if request.headers.get("HX-Request"):
        return render(request, "simulador/_resultado.html", ctx)
    return render(request, "simulador/pagina.html", ctx)
