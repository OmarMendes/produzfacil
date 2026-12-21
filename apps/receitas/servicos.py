"""Liga os modelos ao motor de cálculo (Python puro). O motor não conhece o Django."""
from decimal import Decimal

from django.db import transaction

from apps.ingredientes.models import Ingrediente
from motor import Item, Receita as ReceitaMotor, cru_necessario, custo_unitario, expandir, preco_sugerido, unidades_boas

from .models import ItemReceita, Receita, VersaoReceita


def _chave(item: ItemReceita) -> tuple[str, bool]:
    return (f"r{item.sub_receita_id}", True) if item.sub_receita_id else (f"i{item.ingrediente_id}", False)


def receitas_para_o_motor(extra: dict[int, list[Item]] | None = None) -> dict[str, ReceitaMotor]:
    """Todas as receitas da empresa (versão atual) no formato do motor.

    `extra` acrescenta itens hipotéticos a uma receita ({receita_id: [Item]}), usado para
    testar um ciclo antes de gravar.
    """
    mapa = {}
    for r in Receita.objects.select_related("versao_atual").prefetch_related("versao_atual__itens"):
        v = r.versao_atual
        if v is None:
            continue
        itens = []
        for i in v.itens.all():
            chave, sub = _chave(i)
            itens.append(Item(chave, i.quantidade, sub))
        itens += (extra or {}).get(r.pk, [])
        mapa[f"r{r.pk}"] = ReceitaMotor(v.rendimento, itens)
    return mapa


def existe_ciclo(receita: Receita, sub: Receita) -> bool:
    """True se acrescentar `sub` dentro de `receita` criaria um ciclo."""
    from motor import CicloDeReceita

    mapa = receitas_para_o_motor({receita.pk: [Item(f"r{sub.pk}", Decimal(1), True)]})
    try:
        expandir(f"r{receita.pk}", mapa)
    except CicloDeReceita:
        return True
    return False


def consumo_por_lote(receita: Receita) -> dict[int, Decimal]:
    """Ingredientes *comprados* (crus) consumidos por um lote, na unidade base (D8).

    Sub-receitas são abertas pelo motor; itens preparados voltam ao cru pelo rendimento do preparo.
    """
    basicos = expandir(f"r{receita.pk}", receitas_para_o_motor())
    ids = [int(k[1:]) for k in basicos]
    por_id = {i.pk: i for i in Ingrediente.objects.filter(pk__in=ids)}
    cru: dict[int, Decimal] = {}
    for chave, qtd in basicos.items():
        ing = por_id[int(chave[1:])]
        if ing.eh_preparado:
            qtd, ing = cru_necessario(qtd, ing.rendimento_preparo), por_id.get(ing.origem_id) or ing.origem
        cru[ing.pk] = cru.get(ing.pk, Decimal(0)) + qtd
    return cru


def custo(receita: Receita) -> dict:
    """Custo do lote e por unidade. `completo=False` se faltar custo em algum ingrediente."""
    v = receita.versao_atual
    consumo = consumo_por_lote(receita)
    medios = {i.pk: i.custo_medio for i in Ingrediente.objects.filter(pk__in=consumo)}
    sem_custo = [pk for pk in consumo if medios[pk] is None]
    total = sum((q * medios[pk] for pk, q in consumo.items() if medios[pk] is not None), Decimal(0))
    por_unidade = None
    if not sem_custo and consumo:
        unidades = unidades_boas(1, v.rendimento, v.perda)
        if unidades > 0:
            por_unidade = custo_unitario(consumo, medios, unidades)
    return {"lote": total, "por_unidade": por_unidade, "completo": not sem_custo, "sem_custo": sem_custo}


@transaction.atomic
def criar_receita(nome, tipo, unidade, rendimento, perda, peso_unitario=None, margem=None, preco_venda=None) -> Receita:
    r = Receita.objects.create(
        nome=nome, tipo=tipo, unidade=unidade, peso_unitario=peso_unitario, margem_desejada=margem, preco_venda=preco_venda
    )
    v = VersaoReceita.objects.create(receita=r, numero=1, rendimento=rendimento, perda=perda)
    r.versao_atual = v
    r.save(update_fields=["versao_atual"])
    return r


@transaction.atomic
def nova_versao(receita: Receita) -> VersaoReceita:
    """Copia a versão atual (itens inclusive) para uma nova, que passa a ser a atual."""
    antiga = receita.versao_atual
    nova = VersaoReceita.objects.create(
        receita=receita, numero=antiga.numero + 1, rendimento=antiga.rendimento, perda=antiga.perda
    )
    ItemReceita.objects.bulk_create(
        ItemReceita(
            versao=nova, ingrediente_id=i.ingrediente_id, sub_receita_id=i.sub_receita_id,
            quantidade=i.quantidade, empresa_id=receita.empresa_id,
        )
        for i in antiga.itens.all()
    )
    receita.versao_atual = nova
    receita.save(update_fields=["versao_atual"])
    return nova


def preco(receita: Receita, custo_por_unidade) -> dict:
    """Preço sugerido pela margem desejada e a margem real do preço atual (D12). Valores None se faltar dado."""
    sugerido = None
    if custo_por_unidade is not None and receita.margem_desejada is not None:
        sugerido = preco_sugerido(custo_por_unidade, receita.margem_desejada)
    real = lucro = None
    if custo_por_unidade is not None and receita.preco_venda:
        lucro = receita.preco_venda - custo_por_unidade
        real = lucro / receita.preco_venda
    return {"sugerido": sugerido, "margem_real": real, "lucro": lucro}
