# CLAUDE.md — ProduzFácil

Planejador de produção para pequenos fabricantes de salgados (SaaS multiempresa). Respostas ao usuário e textos de produto em **português do Brasil**.

## Antes de qualquer ação

**Leia `docs/AGENT_HANDOFF.md` inteiro** (estado atual, arquivos protegidos, proibições, travas) e **atualize-o ao terminar** (estado, log de mudanças, pendências). Nunca sobrescreva arquivo existente sem lê-lo; use edições pontuais.

## Fonte de verdade

Leia antes de mexer em código. Em conflito, vale a ordem: `docs/DECISIONS.md` > `docs/BUSINESS_RULES.md` > demais docs > `docs/ProduzFacil Projeto v2.docx`.

- `docs/PRD.md` — produto, escopo por versão, planos
- `docs/ARCHITECTURE.md` — stack, estrutura, isolamento, operação
- `docs/DATABASE.md` — entidades e RLS
- `docs/BUSINESS_RULES.md` — fórmulas e testes de aceitação
- `docs/ROADMAP.md` — fases e critérios
- `docs/DECISIONS.md` — resoluções D1–D17 (só se acrescenta)
- `docs/AGENT_HANDOFF.md` — proteção, travas, log e passagem entre agentes

## Stack

Python 3.13, Django 5.2 LTS, Templates + HTMX, Bootstrap 5, PostgreSQL, pytest + pytest-django, Docker Compose em desenvolvimento; em produção, Easypanel (Traefik) com serviços app (Dockerfile) e PostgreSQL — ver `docs/DEPLOY_EASYPANEL.md`. Celery/Redis só quando necessário. Mobile-first.

## Regras inegociáveis

1. **`motor/` é Python puro**: não importa Django, ORM nem I/O. Usa `Decimal` (nunca float). Tem testes próprios.
2. Os testes T1–T14 de `BUSINESS_RULES.md` §12 são o contrato do motor: escreva-os antes da implementação.
3. **Isolamento entre empresas**: todo modelo de negócio tem `empresa_id` e usa o gerenciador central; nunca filtrar à mão na view. RLS no PostgreSQL com usuário que não é dono nem superusuário. Testes de acesso cruzado rodam em PostgreSQL real.
4. **Estoque é imutável**: movimentos só são inseridos; correção é novo movimento. Simular nunca baixa estoque.
5. Versão de receita usada em ordem nunca muda.
6. Funcionário nunca recebe custo, preço, margem ou valores (nem em fragmentos HTMX).
7. Webhook de pagamento: validar assinatura e processar uma única vez (id do evento único).
8. Respeitar o escopo da versão: **nada da V1.1 antes do piloto**; PDV, fiscal, delivery e IA ficam fora.
9. Tabela de negócio nova: herdar de `EmpresaModel` e aplicar `politica_empresa()` na migração. Empresa só se cria por `criar_empresa()`.
10. Mudou uma regra? Atualize o doc e registre em `DECISIONS.md` no mesmo commit.

## Convenções

- Nomes de domínio em português (Receita, Ingrediente, MovimentoEstoque); código-infra em inglês é aceitável.
- Interface com palavras da cozinha, botões grandes, poucos campos por tela.
- Quantidades armazenadas na unidade base (g, ml, un).
- Configurações em `config/settings/{base,desenvolvimento,producao}.py`; segredos por variável de ambiente, nunca no git.

## Comandos

Ver `README.md`. Resumo (PowerShell): `docker compose up -d`; `.venv\Scripts\Activate.ps1`; **migrar sempre com** `python manage.py migrate --database=owner` (o usuário `default` não é dono das tabelas); `python manage.py runserver`; testes: `pytest` (exige o PostgreSQL do Docker no ar).

## Trabalho com o Claude

- Não commitar nem enviar sem pedido.
- Em dúvida de regra de negócio, consulte `DECISIONS.md` antes de perguntar.
