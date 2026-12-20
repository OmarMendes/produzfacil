"""Primeira barreira: o gerenciador central filtra por empresa."""
import pytest

from apps.empresas.contexto import contexto
from apps.ingredientes.models import Ingrediente


def test_gerenciador_filtra_pela_empresa_do_contexto(cenario):
    with contexto(cenario.ua.pk, cenario.ea):
        assert list(Ingrediente.objects.values_list("nome", flat=True)) == ["Farinha A"]
    with contexto(cenario.ub.pk, cenario.eb):
        assert list(Ingrediente.objects.values_list("nome", flat=True)) == ["Farinha B"]


def test_gerenciador_sem_empresa_devolve_vazio(cenario):
    assert list(Ingrediente.objects.all()) == []


def test_salvar_define_a_empresa_do_contexto(cenario):
    with contexto(cenario.ua.pk, cenario.ea):
        novo = Ingrediente.objects.create(nome="Leite", unidade_base="ml")
        assert novo.empresa_id == cenario.ea


def test_salvar_sem_empresa_no_contexto_falha(cenario):
    with pytest.raises(RuntimeError):
        Ingrediente.objects.create(nome="Sem dono", unidade_base="g")
