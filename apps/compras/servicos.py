"""Lista de compras consolidada, arredondada por embalagem (BUSINESS_RULES §9)."""
from decimal import Decimal
from urllib.parse import quote

from apps.ingredientes.models import EmbalagemCompra
from apps.ingredientes.unidades import exibir
from motor import embalagens as n_embalagens

ZERO = Decimal(0)


def montar(a_comprar, ingredientes):
    """`a_comprar`: {ingrediente_id: quantidade em unidade base}. Devolve linhas e o custo total estimado."""
    primeira = {}
    for e in EmbalagemCompra.objects.filter(ingrediente_id__in=list(a_comprar)).order_by("id"):
        primeira.setdefault(e.ingrediente_id, e)  # a primeira cadastrada vale (D20)
    linhas, total, completo = [], ZERO, True
    for pk, qtd in sorted(a_comprar.items(), key=lambda kv: ingredientes[kv[0]].nome):
        ing, emb = ingredientes[pk], primeira.get(pk)
        if emb:
            n = n_embalagens(qtd, emb.tamanho)
            texto = f"{n} × {emb.nome}"
            detalhe = f"{exibir(n * emb.tamanho, ing.unidade_base)} (precisa de {exibir(qtd, ing.unidade_base)})"
            custo = n * emb.preco if emb.preco is not None else None
        else:
            n, texto, detalhe = None, exibir(qtd, ing.unidade_base), ""
            custo = qtd * ing.custo_medio if ing.custo_medio is not None else None
        if custo is None:
            completo = False
        else:
            total += custo
        linhas.append({"ing": ing, "texto": texto, "detalhe": detalhe, "custo": custo})
    return {"linhas": linhas, "total": total, "completo": completo}


def texto_whatsapp(lista, empresa_nome, com_valores):
    """Texto simples para colar/enviar. Sem valores para o funcionário (D10)."""
    partes = [f"*Lista de compras - {empresa_nome}*"]
    for l in lista["linhas"]:
        linha = f"- {l['ing'].nome}: {l['texto']}"
        if com_valores and l["custo"] is not None:
            linha += f" (R$ {l['custo']:.2f})".replace(".", ",")
        partes.append(linha)
    if com_valores and lista["linhas"]:
        partes.append(f"Total estimado: R$ {lista['total']:.2f}".replace(".", ",") + ("" if lista["completo"] else " (parcial)"))
    return "\n".join(partes)


def link_whatsapp(texto):
    return "https://wa.me/?text=" + quote(texto)
