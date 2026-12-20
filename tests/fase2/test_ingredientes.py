from decimal import Decimal as D

from django.urls import reverse

from apps.ingredientes.models import Ingrediente


def test_cria_preparado_pela_tela(client, fa):
    cru = fa.ingrediente("Frango cru")
    client.force_login(fa.dono)
    r = client.post(reverse("ingredientes:criar"), {
        "nome": "Frango desfiado", "unidade_base": "g", "estoque_minimo": "0",
        "origem": cru.pk, "rendimento_percentual": "60"})
    assert r.status_code == 302
    with fa.ctx():
        p = Ingrediente.objects.get(nome="Frango desfiado")
        assert p.origem_id == cru.pk and p.rendimento_preparo == D("0.6")


def test_preparado_exige_rendimento_e_mesma_unidade(client, fa):
    cru = fa.ingrediente("Frango cru")
    client.force_login(fa.dono)
    r = client.post(reverse("ingredientes:criar"), {
        "nome": "X", "unidade_base": "g", "estoque_minimo": "0", "origem": cru.pk})
    assert r.status_code == 200 and "quanto o preparo rende" in r.content.decode()
    r = client.post(reverse("ingredientes:criar"), {
        "nome": "X", "unidade_base": "ml", "estoque_minimo": "0", "origem": cru.pk, "rendimento_percentual": "50"})
    assert r.status_code == 200 and "mesma unidade" in r.content.decode()


def test_preparado_nao_pode_ser_origem_de_preparado(client, fa):
    cru = fa.ingrediente("Frango cru")
    des = fa.ingrediente("Desfiado", origem=cru, rendimento_preparo=D("0.6"))
    client.force_login(fa.dono)
    r = client.post(reverse("ingredientes:criar"), {
        "nome": "Y", "unidade_base": "g", "estoque_minimo": "0", "origem": des.pk, "rendimento_percentual": "50"})
    assert r.status_code == 200  # só ingredientes crus aparecem como origem


def test_funcionario_ve_a_lista_mas_nao_edita(client, fa):
    f = fa.ingrediente("Farinha")
    client.force_login(fa.func)
    html = client.get(reverse("ingredientes:lista")).content.decode()
    assert "Farinha" in html and "Excluir" not in html and "+ Novo" not in html
    assert client.get(reverse("ingredientes:criar")).status_code == 403
    assert client.get(reverse("ingredientes:editar", args=[f.pk])).status_code == 403
    assert client.post(reverse("ingredientes:excluir", args=[f.pk])).status_code == 403
