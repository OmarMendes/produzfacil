from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.empresas.decorators import dono_required, empresa_required
from apps.ingredientes.models import Ingrediente
from apps.ingredientes.unidades import exibir

from . import servicos
from .forms import CompraForm, ContagemForm, CustoForm
from .models import MovimentoEstoque


@empresa_required
def visao(request):
    mapa = servicos.saldos()
    linhas = []
    for ing in Ingrediente.objects.filter(origem__isnull=True):
        s = mapa.get(ing.pk, 0)
        linhas.append({
            "ing": ing, "saldo": exibir(s, ing.unidade_base), "baixo": s < ing.estoque_minimo,
            "custo": ing.custo_medio,
        })
    pendentes = MovimentoEstoque.objects.filter(tipo="compra", custo_unitario__isnull=True).count()
    return render(request, "estoque/visao.html", {"linhas": linhas, "pendentes": pendentes})


def _inicial(request):
    return {"ingrediente": request.GET.get("ingrediente")}


@empresa_required
def compra(request):
    dono = request.vinculo.eh_dono
    form = CompraForm(request.POST or None, initial=_inicial(request), mostrar_valor=dono)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        try:
            servicos.registrar_compra(
                d["ingrediente"], d["quantidade_base"], request.user,
                custo_total=d.get("valor_total") if dono else None, observacao=d.get("observacao", ""),
            )
        except servicos.ErroEstoque as e:
            form.add_error(None, str(e))
        else:
            messages.success(request, "Entrada registrada.")
            return redirect("estoque:visao")
    return render(request, "estoque/form.html", {"form": form, "titulo": "Registrar compra", "botao": "Registrar entrada"})


@empresa_required
def contagem(request):
    form = ContagemForm(request.POST or None, initial=_inicial(request))
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        try:
            mov = servicos.registrar_contagem(d["ingrediente"], d["quantidade_base"], request.user, d.get("observacao", ""))
        except servicos.ErroEstoque as e:
            form.add_error(None, str(e))
        else:
            messages.success(request, "Estoque ajustado." if mov else "Contagem igual ao saldo: nada a ajustar.")
            return redirect("estoque:visao")
    return render(request, "estoque/form.html", {"form": form, "titulo": "Contar estoque", "botao": "Salvar contagem"})


@empresa_required
def historico(request, pk):
    ing = get_object_or_404(Ingrediente.objects, pk=pk, origem__isnull=True)
    movs = [
        {"m": m, "texto": exibir(m.quantidade, ing.unidade_base)}
        for m in MovimentoEstoque.objects.filter(ingrediente=ing).select_related("criado_por")[:100]
    ]
    saldo = exibir(servicos.saldo(ing.pk), ing.unidade_base)
    return render(request, "estoque/historico.html", {"ing": ing, "movs": movs, "saldo": saldo, "form_custo": CustoForm()})


@dono_required
@require_POST
def completar_custo(request, pk):
    mov = get_object_or_404(MovimentoEstoque.objects, pk=pk)
    form = CustoForm(request.POST)
    if form.is_valid():
        try:
            servicos.completar_custo(mov, form.cleaned_data["valor_total"])
            messages.success(request, "Custo registrado.")
        except servicos.ErroEstoque as e:
            messages.error(request, str(e))
    else:
        messages.error(request, "Informe um valor válido.")
    return redirect("estoque:historico", pk=mov.ingrediente_id)
