"""Fluxo completo pelo navegador (cliente de testes do Django)."""
import pytest
from django.db import connection
from django.urls import reverse

from apps.empresas.contexto import contexto
from apps.empresas.models import Empresa, UsuarioEmpresa
from apps.ingredientes.models import Ingrediente

from .conftest import SENHA, consulta


def nomes_da_empresa(usuario, empresa_id):
    with contexto(usuario.pk, empresa_id):
        return sorted(Ingrediente.objects.values_list("nome", flat=True))


def test_paginas_exigem_login(client, cenario):
    for url in (reverse("painel"), reverse("ingredientes:lista"), reverse("ingredientes:editar", args=[cenario.ib])):
        r = client.get(url)
        assert r.status_code == 302 and reverse("contas:entrar") in r["Location"]


def test_cadastro_cria_usuario_empresa_e_vinculo_de_dono(client, db):
    r = client.post(reverse("contas:cadastro"), {
        "empresa": "Coxinhas da Ana", "nome": "Ana", "email": "ANA@exemplo.com",
        "senha": SENHA, "senha2": SENHA,
    })
    assert r.status_code == 302
    painel = client.get(reverse("painel"))
    assert painel.status_code == 200 and "Coxinhas da Ana" in painel.content.decode()
    assert "Dono" in painel.content.decode()


def test_cadastro_recusa_email_repetido_e_senha_fraca(client, cenario):
    r = client.post(reverse("contas:cadastro"), {
        "empresa": "X", "nome": "X", "email": "a@exemplo.com", "senha": SENHA, "senha2": SENHA})
    assert r.status_code == 200 and "já está cadastrado" in r.content.decode()
    r = client.post(reverse("contas:cadastro"), {
        "empresa": "X", "nome": "X", "email": "novo@exemplo.com", "senha": "12345678", "senha2": "12345678"})
    assert r.status_code == 200 and client.get(reverse("painel")).status_code == 302


def test_login_e_logout(client, cenario):
    assert client.post(reverse("contas:entrar"), {"username": "a@exemplo.com", "password": "errada"}).status_code == 200
    r = client.post(reverse("contas:entrar"), {"username": "A@exemplo.com", "password": SENHA})
    assert r.status_code == 302
    assert client.get(reverse("painel")).status_code == 200
    client.post(reverse("contas:sair"))
    assert client.get(reverse("painel")).status_code == 302


def test_lista_mostra_apenas_ingredientes_da_propria_empresa(client, cenario):
    client.force_login(cenario.ua)
    html = client.get(reverse("ingredientes:lista")).content.decode()
    assert "Farinha A" in html and "Farinha B" not in html


def test_abrir_ingrediente_de_outra_empresa_e_negado(client, cenario):
    client.force_login(cenario.ua)
    assert client.get(reverse("ingredientes:editar", args=[cenario.ib])).status_code == 404
    assert client.post(reverse("ingredientes:editar", args=[cenario.ib]),
                       {"nome": "Hackeado", "unidade_base": "g", "estoque_minimo": "0"}).status_code == 404
    assert client.post(reverse("ingredientes:excluir", args=[cenario.ib])).status_code == 404
    assert nomes_da_empresa(cenario.ub, cenario.eb) == ["Farinha B"]  # intacto


def test_crud_dentro_da_propria_empresa(client, cenario):
    client.force_login(cenario.ua)
    r = client.post(reverse("ingredientes:criar"), {"nome": "Leite", "unidade_base": "ml", "estoque_minimo": "2"})
    assert r.status_code == 302
    assert nomes_da_empresa(cenario.ua, cenario.ea) == ["Farinha A", "Leite"]
    # mesmo nome na outra empresa é permitido; repetido na mesma, não
    client.post(reverse("ingredientes:criar"), {"nome": "leite", "unidade_base": "ml", "estoque_minimo": "0"})
    assert nomes_da_empresa(cenario.ua, cenario.ea) == ["Farinha A", "Leite"]
    client.post(reverse("ingredientes:excluir", args=[cenario.ia]))
    assert nomes_da_empresa(cenario.ua, cenario.ea) == ["Leite"]


def test_mesmo_nome_em_empresas_diferentes_e_permitido(client, cenario):
    client.force_login(cenario.ub)
    r = client.post(reverse("ingredientes:criar"), {"nome": "Farinha A", "unidade_base": "g", "estoque_minimo": "0"})
    assert r.status_code == 302


def test_contexto_nao_vaza_depois_da_requisicao(client, cenario):
    client.force_login(cenario.ua)
    client.get(reverse("ingredientes:lista"))
    assert consulta("SELECT app_empresa_id(), app_usuario_id()") == [(None, None)]


def test_usuario_em_duas_empresas_escolhe_e_nao_mistura(client, cenario):
    # A passa a ter vínculo também com a empresa de B? Não: criamos uma segunda empresa própria.
    from apps.empresas.servicos import criar_empresa
    with contexto(cenario.ua.pk, None):
        e2 = criar_empresa(cenario.ua.pk, "Segunda fábrica de A")
    client.force_login(cenario.ua)
    r = client.get(reverse("painel"))
    assert r.status_code == 302 and r["Location"] == reverse("empresas:selecionar")  # precisa escolher
    assert client.post(reverse("empresas:selecionar"), {"empresa": e2}).status_code == 302
    assert "Farinha A" not in client.get(reverse("ingredientes:lista")).content.decode()
    client.post(reverse("empresas:selecionar"), {"empresa": cenario.ea})
    assert "Farinha A" in client.get(reverse("ingredientes:lista")).content.decode()


def test_nao_da_para_escolher_empresa_de_outro_usuario(client, cenario):
    client.force_login(cenario.ua)
    assert client.post(reverse("empresas:selecionar"), {"empresa": cenario.eb}).status_code == 404


def test_empresa_adulterada_na_sessao_e_ignorada(client, cenario):
    client.force_login(cenario.ua)
    sessao = client.session
    sessao["empresa_ativa_id"] = cenario.eb  # tentativa de forjar
    sessao.save()
    html = client.get(reverse("ingredientes:lista")).content.decode()
    assert "Farinha B" not in html and "Farinha A" in html
