from django.shortcuts import render

from apps.empresas.decorators import empresa_required
from apps.simulador import servicos as sim

from . import servicos


@empresa_required
def lista(request):
    receitas = sim.produtos_simulaveis()
    resultado = sim.calcular(request.GET, receitas) if receitas else {"opcoes": sim.Opcoes(), "simulacao": None}
    simulacao = resultado["simulacao"]
    dono = request.vinculo.eh_dono
    compras = texto = link = None
    if simulacao:
        compras = servicos.montar(simulacao["a_comprar"], simulacao["ingredientes"])
        texto = servicos.texto_whatsapp(compras, request.empresa.nome, dono)
        link = servicos.link_whatsapp(texto)
    return render(request, "compras/lista.html", {
        "linhas": [{"r": r, "q": request.GET.get(f"q_{r.pk}", ""), "p": request.GET.get(f"p_{r.pk}", "")} for r in receitas],
        "opcoes": resultado["opcoes"], "compras": compras, "texto": texto, "link": link,
        "ver_valores": dono, "sem_receitas": not receitas, "tem_pedido": simulacao is not None,
    })
