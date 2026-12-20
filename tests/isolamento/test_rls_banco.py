"""Segunda barreira: o PostgreSQL recusa o acesso mesmo sem passar pelo gerenciador do Django."""
import pytest
from django.db import DatabaseError, connection, transaction

from apps.empresas.contexto import contexto
from apps.ingredientes.models import Ingrediente

from .conftest import consulta

SQL_NOMES = "SELECT nome FROM ingredientes_ingrediente ORDER BY nome"


def test_usuario_da_aplicacao_nao_e_dono_nem_superusuario(db):
    super_, bypass = consulta(
        "SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user"
    )[0]
    assert super_ is False and bypass is False
    dono = consulta(
        "SELECT tableowner FROM pg_tables WHERE tablename = 'ingredientes_ingrediente'"
    )[0][0]
    assert dono != connection.settings_dict["USER"]


def test_toda_tabela_com_empresa_id_tem_rls_ligado_e_forcado(db):
    """Guarda para o futuro: tabela nova de negócio sem RLS faz este teste falhar."""
    tabelas = consulta(
        """SELECT c.relname, c.relrowsecurity, c.relforcerowsecurity
           FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
           JOIN pg_attribute a ON a.attrelid = c.oid AND a.attname = 'empresa_id' AND NOT a.attisdropped
           WHERE n.nspname = 'public' AND c.relkind = 'r'"""
    )
    assert tabelas, "nenhuma tabela de negócio encontrada"
    # Tabelas de identidade: RLS ligado, mas não forçado, porque criar_empresa()
    # (SECURITY DEFINER, roda como dono) precisa inserir o vínculo de dono.
    identidade = {"empresas_usuarioempresa"}
    sem_rls = [t[0] for t in tabelas if not t[1]]
    sem_force = [t[0] for t in tabelas if not t[2] and t[0] not in identidade]
    assert sem_rls == [] and sem_force == []


def test_sem_contexto_nenhuma_linha_e_visivel(cenario):
    assert consulta(SQL_NOMES) == []
    assert consulta("SELECT id FROM empresas_empresa") == []
    assert consulta("SELECT id FROM empresas_usuarioempresa") == []


def test_cada_empresa_ve_so_os_seus_dados(cenario):
    with contexto(cenario.ua.pk, cenario.ea):
        assert consulta(SQL_NOMES) == [("Farinha A",)]
    with contexto(cenario.ub.pk, cenario.eb):
        assert consulta(SQL_NOMES) == [("Farinha B",)]


def test_empresa_e_vinculos_so_do_proprio_usuario(cenario):
    with contexto(cenario.ua.pk, None):
        assert [r[0] for r in consulta("SELECT id FROM empresas_empresa")] == [cenario.ea]
        assert [r[0] for r in consulta("SELECT empresa_id FROM empresas_usuarioempresa")] == [cenario.ea]


def test_empresa_ativa_adulterada_nao_vaza_quando_o_usuario_nao_tem_vinculo(cenario):
    # O banco confia no contexto; quem valida o vínculo é o middleware (testado em test_http).
    # Aqui só documentamos que o RLS usa exatamente o que foi definido:
    with contexto(cenario.ua.pk, cenario.eb):
        assert consulta(SQL_NOMES) == [("Farinha B",)]


def test_gravar_em_outra_empresa_e_recusado_pelo_banco(cenario):
    with contexto(cenario.ua.pk, cenario.ea):
        with pytest.raises(DatabaseError, match="row-level security"), transaction.atomic():
            Ingrediente._base_manager.create(empresa_id=cenario.eb, nome="Invasor", unidade_base="g")


def test_alterar_e_apagar_dados_de_outra_empresa_nao_afeta_nada(cenario):
    with contexto(cenario.ua.pk, cenario.ea):
        assert Ingrediente._base_manager.filter(pk=cenario.ib).update(nome="Hackeado") == 0
        assert Ingrediente._base_manager.filter(pk=cenario.ib).delete()[0] == 0
    with contexto(cenario.ub.pk, cenario.eb):
        assert consulta(SQL_NOMES) == [("Farinha B",)]


def test_mover_linha_para_outra_empresa_e_recusado(cenario):
    with contexto(cenario.ua.pk, cenario.ea):
        with pytest.raises(DatabaseError, match="row-level security"), transaction.atomic():
            Ingrediente._base_manager.filter(pk=cenario.ia).update(empresa_id=cenario.eb)


def test_app_nao_cria_empresa_por_insert_direto(cenario):
    with contexto(cenario.ua.pk, None):
        with pytest.raises(DatabaseError), transaction.atomic():
            consulta("INSERT INTO empresas_empresa (nome, criada_em) VALUES ('Fantasma', now())")


def test_criar_empresa_exige_usuario_do_contexto(cenario):
    from apps.empresas.servicos import criar_empresa

    with contexto(cenario.ua.pk, None):
        with pytest.raises(DatabaseError, match="usuario diferente"), transaction.atomic():
            criar_empresa(cenario.ub.pk, "Roubada")  # tentando criar em nome de outro usuário


def test_app_nao_consegue_desligar_o_rls(cenario):
    with pytest.raises(DatabaseError), transaction.atomic():
        consulta("ALTER TABLE ingredientes_ingrediente DISABLE ROW LEVEL SECURITY")


def test_contexto_exige_transacao_aberta():
    from apps.empresas.contexto import definir_contexto

    with pytest.raises(RuntimeError):
        definir_contexto(1, 1)
