# ARCHITECTURE — ProduzFácil

> Fonte: `docs/ProduzFacil Projeto v2.docx`, seções 7, 8, 9 e 11.

## 1. Estilo

Monólito modular em Django — mais simples de desenvolver, hospedar e manter que microsserviços.

## 2. Stack

| Camada | Tecnologia |
|---|---|
| Backend | Python 3.13, Django 5.2 LTS |
| Interface | Django Templates + HTMX |
| Estilo | Bootstrap 5 |
| Banco | PostgreSQL |
| Tarefas | Celery + Redis, **só quando necessário** |
| API futura | Django REST Framework (v2) |
| Deploy | Easypanel na VPS (Traefik faz o HTTPS); serviços `app` (Dockerfile) e `db` (PostgreSQL 17). Docker Compose só em desenvolvimento |
| PDF | WeasyPrint |
| Testes | pytest, pytest-django |
| Pagamentos | Gateway brasileiro, com Pix e Pix Automático |

**Ciclo de vida:** Django 5.2 LTS recebe correções de segurança até abril de 2028. Migrar para o 6.2 LTS (previsto abril de 2027) quando as bibliotecas usadas o suportarem.

## 3. Estrutura do repositório

```
produzfacil/
  config/settings/        base, desenvolvimento, produção
  apps/
    contas/  empresas/  assinaturas/
    ingredientes/  estoque/  receitas/
    simulador/  compras/  producao/
    custos/  relatorios/
  motor/                  cálculo em Python puro, sem Django
  templates/  static/  tests/  docs/
  manage.py  pyproject.toml
```

### Responsabilidades dos apps

| App | Responsabilidade |
|---|---|
| contas | Usuários, autenticação, perfis (dono/funcionário) |
| empresas | Empresa (tenant) e vínculo usuário–empresa |
| assinaturas | Planos, assinatura, webhook do gateway |
| ingredientes | Cadastro, unidades, conversões, embalagens de compra, fornecedores |
| estoque | Movimentos e saldo (V1); lotes com validade e reservas (V1.1) |
| receitas | Receitas, versões, itens, sub-receitas |
| simulador | Telas e orquestração do simulador (chama o motor) |
| compras | Lista de compras, arredondamento por embalagem, texto para WhatsApp |
| producao | Ordens de produção, consumo, rendimento real, produto acabado (v1.1) |
| custos | Custo por unidade, preço sugerido, custos adicionais (V1.1). Criar o app só quando houver tela/modelo |
| relatorios | Relatórios (plano Negócio). Criar o app só quando houver tela/modelo |

### O motor de cálculo (`motor/`)

- Python puro, **sem dependência de Django** (nem de ORM/telas).
- Usa `Decimal`; testado isoladamente.
- Os apps leem dados do banco, montam estruturas simples, chamam o motor e exibem o resultado. Regras em BUSINESS_RULES.md.

## 4. Isolamento entre empresas (multi-tenant)

Modelo: **banco compartilhado, `empresa_id` nas tabelas de negócio.**

Defesa em duas camadas:

1. **Aplicação:** filtro por empresa centralizado em um gerenciador (manager) comum a todos os modelos de negócio — nunca repetido à mão em cada tela.
2. **Banco:** Row-Level Security (RLS) no PostgreSQL. A aplicação conecta com um usuário de banco que **não é dono das tabelas nem superusuário** (donos e superusuários ignoram RLS), e define a empresa corrente **a cada transação**.

Testes obrigatórios: tentar ler e alterar dados de outra empresa deve falhar (por exemplo, "usuário de outra empresa abre a receita" → acesso negado).

Empresa ativa (D9):
- Um usuário pode pertencer a várias empresas (`UsuarioEmpresa`); a sessão guarda a **empresa ativa**, escolhida no login (sem seletor se houver só uma).
- Um middleware define a empresa na transação do banco a cada requisição; sem empresa, nenhuma linha é visível.
- Tarefas assíncronas (Celery) recebem `empresa_id` explícito e o definem ao abrir a transação.
- Migrações rodam com um usuário de banco diferente (dono das tabelas); o da aplicação não é dono nem superusuário.
- Login e troca de empresa usam políticas próprias nas tabelas de usuário.

## 5. Segurança e conformidade

- Perfis dono/funcionário; funcionário não vê custos nem margens (a restrição deve valer também em respostas parciais HTMX e, futuramente, na API).
- LGPD: dados mínimos, política de privacidade publicada, exportação e exclusão de dados.
- Pagamentos ficam atrás de uma interface própria (app `assinaturas`); o gateway é escolhido na fase 6 por Pix Automático, webhook assinado, taxa e recorrência (D15).
- Cobrança: confirmada pelo webhook do gateway, **validado** (assinatura) e **processado uma única vez** (idempotência via `EventoPagamento`).

## 6. Interface

- Server-side rendering com HTMX: o simulador atualiza o resultado na própria página.
- Mobile-first, Bootstrap 5.
- WeasyPrint gera PDF (ficha de produção para imprimir, v1.1). Lista de compras sai como texto para WhatsApp.

## 7. Operação na VPS

- Conferir memória, disco e sistema antes do primeiro deploy.
- Serviços no Easypanel: aplicação Django (gunicorn + WhiteNoise) e PostgreSQL — **banco não exposto à internet**; HTTPS pelo Traefik do painel. Redis/Celery só se necessário. Passo a passo em `docs/DEPLOY_EASYPANEL.md` (D23).
- Backup diário **fora da VPS**; teste de restauração mensal.
- Ambiente de teste separado do de produção; atualização por um comando documentado.
- Registro de erros e alerta de indisponibilidade.

## 8. Testes

- pytest + pytest-django.
- Motor: testes unitários e de aceitação (BUSINESS_RULES.md §10).
- Isolamento: testes de acesso cruzado entre empresas, rodando contra RLS real (PostgreSQL, não SQLite).
