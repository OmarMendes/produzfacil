from decimal import Decimal

from django.contrib import messages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.empresas.decorators import dono_required, empresa_required
from apps.ingredientes.unidades import exibir

from . import servicos
from .forms import ItemForm, ReceitaForm
from .models import ItemReceita, Receita


def _fracao(percentual):
    return None if percentual is None else percentual / 100


def _receita(pk):
    return get_object_or_404(Receita.objects.select_related("versao_atual"), pk=pk)


@empresa_required
def lista(request):
    receitas = Receita.objects.select_related("versao_atual").prefetch_related("versao_atual__itens")
    linhas = []
    for r in receitas:
        c = servicos.custo(r) if request.vinculo.eh_dono and r.versao_atual.itens.all() else None
        linhas.append({"r": r, "itens": len(r.versao_atual.itens.all()), "custo": c})
    return render(request, "receitas/lista.html", {"linhas": linhas})


@dono_required
def criar(request):
    form = ReceitaForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        r = servicos.criar_receita(
            d["nome"], d["tipo"], d["unidade"], d["rendimento"], d["perda_percentual"] / 100, d.get("peso_unitario"),
            margem=_fracao(d.get("margem_percentual")), preco_venda=d.get("preco_venda"),
        )
        messages.success(request, "Receita criada. Agora adicione os ingredientes.")
        return redirect("receitas:detalhe", pk=r.pk)
    return render(request, "receitas/form.html", {"form": form, "titulo": "Nova receita"})


@empresa_required
def detalhe(request, pk):
    r = _receita(pk)
    v = r.versao_atual
    itens = list(v.itens.select_related("ingrediente", "sub_receita"))
    for i in itens:
        i.texto = exibir(i.quantidade, i.ingrediente.unidade_base if i.ingrediente_id else i.sub_receita.unidade)
    consumo = servicos.consumo_por_lote(r) if itens else {}
    from apps.ingredientes.models import Ingrediente

    nomes = {i.pk: i for i in Ingrediente.objects.filter(pk__in=consumo)}
    basicos = sorted(
        ({"nome": nomes[k].nome, "texto": exibir(q, nomes[k].unidade_base)} for k, q in consumo.items()),
        key=lambda x: x["nome"],
    )
    custo = servicos.custo(r) if request.vinculo.eh_dono and itens else None
    contexto = {
        "r": r, "v": v, "itens": itens, "basicos": basicos, "versoes": r.versoes.all(),
        "form": ItemForm(receita=r) if request.vinculo.eh_dono else None,
        "custo": custo,
        "preco": servicos.preco(r, custo["por_unidade"]) if custo and r.tipo == "produto" else None,
        "perda_pct": (v.perda * 100).normalize(),
        "margem_pct": None if r.margem_desejada is None else (r.margem_desejada * 100).normalize(),
    }
    if contexto["preco"] and contexto["preco"]["margem_real"] is not None:
        contexto["margem_real_pct"] = (contexto["preco"]["margem_real"] * 100).quantize(Decimal("0.1"))
    return render(request, "receitas/detalhe.html", contexto)


@dono_required
@require_POST
def adicionar_item(request, pk):
    r = _receita(pk)
    form = ItemForm(request.POST, receita=r)
    if form.is_valid():
        d = form.cleaned_data
        alvo = {"ingrediente": d["ingrediente"]} if "ingrediente" in d else {"sub_receita": d["sub"]}
        ItemReceita.objects.update_or_create(
            versao=r.versao_atual, **alvo, defaults={"quantidade": d["quantidade_final"]}
        )
        messages.success(request, "Item salvo.")
    else:
        for erros in form.errors.values():
            for e in erros:
                messages.error(request, e)
    return redirect("receitas:detalhe", pk=r.pk)


@dono_required
@require_POST
def remover_item(request, pk, item_pk):
    r = _receita(pk)
    get_object_or_404(ItemReceita.objects, pk=item_pk, versao=r.versao_atual).delete()
    messages.success(request, "Item removido.")
    return redirect("receitas:detalhe", pk=r.pk)


@dono_required
def editar(request, pk):
    r = _receita(pk)
    v = r.versao_atual
    inicial = {
        "nome": r.nome, "rendimento": v.rendimento, "perda_percentual": v.perda * 100, "peso_unitario": r.peso_unitario,
        "margem_percentual": None if r.margem_desejada is None else r.margem_desejada * 100, "preco_venda": r.preco_venda,
    }
    form = ReceitaForm(request.POST or None, initial=inicial, receita=r)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        r.nome, r.peso_unitario = d["nome"], d.get("peso_unitario")
        r.margem_desejada, r.preco_venda = _fracao(d.get("margem_percentual")), d.get("preco_venda")
        r.save()
        v.rendimento, v.perda = d["rendimento"], d["perda_percentual"] / 100
        v.save()
        messages.success(request, "Receita atualizada.")
        return redirect("receitas:detalhe", pk=r.pk)
    return render(request, "receitas/form.html", {"form": form, "titulo": "Editar receita"})


@dono_required
@require_POST
def nova_versao(request, pk):
    r = _receita(pk)
    nova = servicos.nova_versao(r)
    messages.success(request, f"Versão {nova.numero} criada. As alterações valem a partir dela.")
    return redirect("receitas:detalhe", pk=r.pk)


@dono_required
@require_POST
def excluir(request, pk):
    r = _receita(pk)
    if r.usada_em.exists():
        messages.error(request, "Esta receita é usada como sub-receita em outra e não pode ser excluída.")
        return redirect("receitas:detalhe", pk=pk)
    with transaction.atomic():  # savepoint: se algo falhar, nada fica pela metade
        r.versao_atual = None
        r.save(update_fields=["versao_atual"])
        r.delete()
    messages.success(request, "Receita excluída.")
    return redirect("receitas:lista")
