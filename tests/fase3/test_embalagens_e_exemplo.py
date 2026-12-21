from decimal import Decimal as D

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.urls import reverse

from apps.empresas.contexto import contexto
from apps.ingredientes.models import EmbalagemCompra, Ingrediente
from apps.receitas.models import Receita

from .conftest import fa, fb  # noqa: F401
from tests.fase2.conftest import Fabrica


def ingr(f, nome):
    with f.ctx():
        return Ingrediente.objects.get(nome=nome)


def test_cadastro_de_embalagem_converte_unidade(client, fa):
    farinha = ingr(fa, "Farinha de trigo")
    client.force_login(fa.dono)
    r = client.post(reverse("ingredientes:embalagens", args=[farinha.pk]),
                    {"nome": "Saco 25 kg", "tamanho": "25", "unidade": "kg", "preco": "99.90"})
    assert r.status_code == 302
    with fa.ctx():
        e = EmbalagemCompra.objects.get(nome="Saco 25 kg")
        assert e.tamanho == 25000 and e.preco == D("99.90")


def test_embalagem_recusa_unidade_incompativel(client, fa):
    farinha = ingr(fa, "Farinha de trigo")
    client.force_login(fa.dono)
    r = client.post(reverse("ingredientes:embalagens", args=[farinha.pk]),
                    {"nome": "Garrafa", "tamanho": "1", "unidade": "l"})
    assert r.status_code == 200 and "densidade" in r.content.decode()


def test_so_a_primeira_embalagem_vale(client, fa):
    farinha = ingr(fa, "Farinha de trigo")
    with fa.ctx():
        EmbalagemCompra.objects.create(ingrediente=farinha, nome="Saco 1 kg", tamanho=D(1000), preco=D(5))
    pk = Receita.objects.none() or None
    with fa.ctx():
        pk = Receita.objects.get(nome="Coxinha de frango").pk
    client.force_login(fa.dono)
    html = client.get(reverse("compras:lista"), {f"q_{pk}": "500"}).content.decode()
    assert "1 × Saco 5 kg" in html and "Saco 1 kg" not in html


def test_funcionario_nao_gerencia_embalagens(client, fa):
    farinha = ingr(fa, "Farinha de trigo")
    client.force_login(fa.func)
    assert client.get(reverse("ingredientes:embalagens", args=[farinha.pk])).status_code == 403


def test_embalagem_isolada_entre_empresas(client, fa, fb):
    farinha = ingr(fa, "Farinha de trigo")
    client.force_login(fb.dono)
    assert client.get(reverse("ingredientes:embalagens", args=[farinha.pk])).status_code == 404
    with fb.ctx():
        assert EmbalagemCompra.objects.count() == 0


def test_preparado_nao_tem_embalagem(client, fa):
    with fa.ctx():
        cru = Ingrediente.objects.get(nome="Frango desfiado")
        prep = Ingrediente.objects.create(nome="Frango frito", unidade_base="g", origem=cru, rendimento_preparo=D("0.8"))
    client.force_login(fa.dono)
    assert client.get(reverse("ingredientes:embalagens", args=[prep.pk])).status_code == 404


def test_comando_carregar_exemplo(db):
    f = Fabrica("c")
    call_command("carregar_exemplo", f.dono.email, stdout=__import__("io").StringIO())
    with f.ctx():
        assert Receita.objects.count() == 2 and Ingrediente.objects.count() == 7
    with pytest.raises(CommandError, match="já tem"):
        call_command("carregar_exemplo", f.dono.email)
    with pytest.raises(CommandError, match="não encontrado"):
        call_command("carregar_exemplo", "ninguem@ex.com")
