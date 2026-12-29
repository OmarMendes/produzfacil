# ProduzFácil

Planejador de produção para pequenos fabricantes de salgados. Documentação em [`docs/`](docs/); regras para agentes em [`CLAUDE.md`](CLAUDE.md).

**Estado:** motor de cálculo, login e empresas com isolamento (RLS), ingredientes, estoque, receitas, simulador, lista de compras e preço sugerido.

## Requisitos (Windows)

- Python 3.12+ (`py --version`)
- Docker Desktop **aberto e rodando**

## Rodar no Windows (PowerShell, na pasta do projeto)

```powershell
copy .env.example .env
docker compose up -d
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
python manage.py migrate --database=owner
python manage.py runserver
```

Abra **http://127.0.0.1:8000/** no navegador.

> Se o PowerShell bloquear o `Activate.ps1`: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
> Nas próximas vezes só são necessários: `docker compose up -d`, `.venv\Scripts\Activate.ps1` e `python manage.py runserver`.

## Dados de exemplo (coxinha do documento)

Depois de se cadastrar pelo site:

```powershell
python manage.py carregar_exemplo seu@email.com
```

Roteiro de teste: [`docs/ROTEIRO_TESTE_FASE3.md`](docs/ROTEIRO_TESTE_FASE3.md).

## Testes

```powershell
docker compose up -d
pytest
```

Os testes usam o banco `produzfacil_test` (criado pelo Docker) e precisam do PostgreSQL no ar. Os testes de `tests/motor` não usam banco.

## Como o banco é protegido

| Papel | Uso | Privilégios |
|---|---|---|
| `pgadmin` | só cria os papéis no 1º start do contêiner | superusuário (o Django nunca o usa) |
| `produzfacil_owner` | roda **migrações** (`--database=owner`) | dono das tabelas |
| `produzfacil_app` | o Django em execução | **não** é dono nem superusuário; sujeito ao RLS |

- Cada tabela de negócio tem `empresa_id` e uma política de RLS: sem empresa definida na transação, nenhuma linha é visível.
- O middleware abre uma transação por requisição e define usuário e empresa (revalidados contra os vínculos).
- Empresas só nascem pela função SQL `criar_empresa()`.
- Nova tabela de negócio: herde de `EmpresaModel` e adicione `politica_empresa("tabela")` na migração. O teste `test_toda_tabela_com_empresa_id_tem_rls_ligado_e_forcado` falha se esquecer.

## Comandos úteis

```powershell
docker compose down            # para o banco (mantém os dados)
docker compose down -v         # APAGA o banco e recria do zero (perde os dados de desenvolvimento)
python manage.py makemigrations
python manage.py migrate --database=owner
```

Se a porta 5433 estiver ocupada, mude `DB_PORT` no `.env` (e recrie o contêiner).
