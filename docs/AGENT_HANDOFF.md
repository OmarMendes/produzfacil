# AGENT_HANDOFF — Proteção do projeto e passagem entre agentes

> **Todo agente (ou pessoa) lê este arquivo inteiro ANTES de qualquer ação e o atualiza ao terminar.** Ele é a memória compartilhada do projeto. Se algo aqui contradiz sua intuição, siga o documento ou pergunte ao responsável (Omar); não improvise.

## 1. Estado atual (atualizar a cada sessão)

| Item | Valor |
|---|---|
| Última atualização | 2026-12-20 |
| Fase do roadmap | Motor + Fases 1, 2 e **3 (simulador, lista de compras, custo e preço sugerido) implementadas**; 130 testes passando. Embalagem de compra feita; **ainda pendentes** (P-07): importação de ingredientes por planilha, modelos prontos, fornecedor. Próxima: fase 4 (piloto) — antes, decidir P-07 |
| Branch | `main` |
| Commit-base conhecido | `afa477d` (Inicio do projeto ProduzFacil) |
| Trabalho não commitado | Nenhum ao fim da sessão de 2026-12-29 (deploy preparado, commitado e enviado) |
| Código existente | `motor/`; `config/`; `apps/contas`, `empresas`, `ingredientes` (+EmbalagemCompra), `estoque`, `receitas` (+margem/preço), `simulador` (serviço, tela HTMX, `exemplo.py`, comando `carregar_exemplo`), `compras`; `templates/`; `tests/motor`, `isolamento`, `fase2`, `fase3`; `docs/ROTEIRO_TESTE_FASE3.md`. Python local 3.12.7 (alvo 3.13) |
| Próximo passo recomendado | Responsável executa `docs/DEPLOY_EASYPANEL.md` (DNS, Postgres, app, migração, backup); depois P-09 (fechar cadastro) antes de convidar clientes; P-07 antes do piloto |
| Pendências abertas | D13 (preços/limites) e D15 (gateway) são hipóteses; D16 (datas do Django) não verificada |

## 2. Arquivos críticos e nível de proteção

| Nível | Arquivos | Regra |
|---|---|---|
| **P0 — intocável sem ordem explícita** | `docs/ProduzFacil Projeto v2.docx` (fonte original), `docs/DECISIONS.md` (só se acrescenta; nunca apagar ou reescrever linhas existentes), histórico do Git | Não editar, mover, renomear nem sobrescrever. Decisão nova = nova linha D*n* ao final. Mudar uma decisão antiga = nova linha que a **substitui** citando o ID antigo |
| **P1 — contratos** | `docs/BUSINESS_RULES.md`, `docs/DATABASE.md`, `docs/ARCHITECTURE.md`, `docs/PRD.md`, `docs/ROADMAP.md`, `CLAUDE.md` | Editar só com **Edit cirúrgico** (nunca regravar o arquivo inteiro). Toda mudança de regra exige linha em `DECISIONS.md` e entrada no log (§6) no mesmo commit |
| **P2 — núcleo de código** (quando existir) | `motor/**`, `tests/` do motor, migrações já aplicadas, políticas RLS, código de webhook de pagamento | Não alterar teste para "fazer passar"; não editar migração já commitada (criar nova); não afrouxar RLS |
| **P3 — comum** | Demais códigos, templates, estáticos | Editar normalmente, com testes |

## 3. Regras de ouro (proibições)

1. **Nunca sobrescrever arquivo existente com Write sem lê-lo antes.** Para mudança parcial, use edição pontual. Regravação completa só se o arquivo foi criado por você na sessão atual ou se o responsável pediu.
2. **Nunca** `git reset --hard`, `git checkout -- <arquivo>`, `git clean -f`, `git push --force`, `git rebase`, `git commit --amend` em commit já compartilhado, nem apagar branches, sem ordem explícita do responsável. Prefira commits novos.
3. **Nunca apagar** arquivos P0/P1, nem mover/renomear sem atualizar todas as referências (`CLAUDE.md`, índices dos docs).
4. **Nunca editar testes de aceitação (T1–T14) para acomodar um código.** Se o teste parecer errado, registre a dúvida em §7 e peça decisão.
5. **Nunca** apagar, editar ou reordenar migrações já commitadas; **nunca** `makemigrations --merge` ou "squash" sem ordem.
6. **Nunca** rodar `flush`, `DROP`, `TRUNCATE`, `reset_db` ou restaurar backup sobre dados reais. Banco de produção só com ordem explícita e backup confirmado.
7. **Nunca** desligar RLS, usar superusuário/dono das tabelas na aplicação, nem remover o filtro central por empresa para "resolver" um erro.
8. **Nunca** commitar segredos (`.env`, chaves de gateway, senhas). Se um segredo vazar, avise o responsável imediatamente.
9. **Nunca** mudar o escopo: nada da V1.1 antes do piloto; PDV, fiscal, delivery e IA ficam fora.
10. **Nunca** trocar tecnologia da stack (Django, HTMX, PostgreSQL etc.) ou versões maiores de dependências sem decisão registrada.
11. **Nunca** commitar nem fazer push sem pedido do responsável. Ao ser pedido, commitar só os arquivos da tarefa (sem `git add -A` às cegas) e nunca incluir arquivos não revistos.
12. **Nunca** afirmar "feito" sem ter rodado os testes. Falha de teste se reporta com a saída real.
13. Em conflito entre documentos, vale: `DECISIONS.md` > `BUSINESS_RULES.md` > demais docs > `.docx`.

## 4. Protocolo de entrada (antes de agir)

1. Ler: este arquivo, `CLAUDE.md`, `docs/DECISIONS.md` e o doc da área em que vai trabalhar.
2. Rodar `git status` e `git log --oneline -10`. Se houver mudanças não commitadas que você não fez, **não as descarte nem as sobrescreva**: leia-as, assuma que são de outro agente e trabalhe em volta delas ou pergunte.
3. Conferir §5 (travas): se a área está reservada por outro agente, não a toque.
4. Registrar a trava (§5) com sua função e arquivos que pretende alterar.
5. Se a tarefa conflita com algum doc, **pare e pergunte**; não decida sozinho contra um documento P0/P1.

## 5. Travas de trabalho (evitam dois agentes na mesma área)

Preencher ao começar e **remover ao terminar**. Trava com mais de 24 h sem atualização é considerada abandonada, mas só pode ser reassumida depois de ler o diff dela e registrar isso no log.

| Agente / sessão | Função | Área e arquivos | Início | Status |
|---|---|---|---|---|
| — | — | — | — | nenhuma trava ativa |

## 6. Registro de mudanças (mais recente primeiro; nunca apagar entradas)

Formato: `AAAA-MM-DD | agente/sessão | o que mudou | arquivos | motivo/ID de decisão | como foi verificado`

| Data | Agente | Mudança | Arquivos | Motivo | Verificação |
|---|---|---|---|---|---|
| 2026-12-29 | Claude (Sonnet 5.5) | Preparação do deploy no Easypanel: Dockerfile (py3.13, gunicorn, WhiteNoise), settings de produção (proxy HTTPS, cookies seguros, HSTS curto, logs em stdout), rota `/saude/`, Bootstrap/HTMX locais (P-08 resolvida), `requirements.txt` de produção + `requirements-dev.txt`, `deploy/` (papéis SQL, backup para Google Drive, teste de restauração, modelo de variáveis), `docs/DEPLOY_EASYPANEL.md`. Decisão D23 | `Dockerfile`, `.dockerignore`, `config/`, `static/`, `templates/base.html`, `deploy/`, `docs/`, `requirements*.txt`, `pyproject.toml` | Pedido do responsável (VPS com Easypanel, domínio produzfacil.omsn8n.com.br, backup no Google Drive) | `pytest` 130 passed no Windows/3.12 **e** no Python 3.13.18 (contêiner); imagem construída (com rodas locais por falha de certificado neste PC); contêiner testado atrás de proxy simulado (saúde, HTTPS, CSRF, cookies, estáticos com hash, ~97 MB); backup+restauração de teste contra Postgres local. **Não verificado:** Easypanel, rclone/Google Drive, certificado do domínio |
| 2026-12-22 | Claude (Sonnet 5.5) | Compra/contagem por embalagem; estoque mínimo com seletor de unidade (gravado na base); unidade base travada quando há uso; arredondamento a 3 casas na origem. Bug achado e corrigido: mínimo convertido (1 kg ÷ densidade 1,4) estourava as casas decimais. Decisão D22 | `apps/ingredientes`, `apps/estoque`, `apps/receitas/forms.py`, `templates/`, `tests/fase3/test_lacunas_unidades.py` | Lacunas apontadas na pergunta do responsável sobre ingrediente x estoque | `pytest`: 130 passed (114 + 16 novos) |
| 2026-12-21 | Claude (Sonnet 5.5) | Fase 3: simulador (capacidade, meta, faltas, saídas por prioridade/proporcional/sobras, HTMX), lista de compras com embalagens, custo estimado e texto/link de WhatsApp, margem e preço sugerido nas receitas, EmbalagemCompra (RLS), exemplo carregável da coxinha do documento, roteiro de teste. Decisões D20, D21 | `apps/simulador`, `apps/compras`, `apps/ingredientes`, `apps/receitas`, `templates/`, `tests/fase3`, `docs/` | Pedido do responsável (prompt 5) | `pytest`: 114 passed (86 anteriores + 28 novos), incluindo os testes de aceitação do documento (300, 285, faltas, 6 lotes, acesso negado) |
| 2026-12-20 | Claude (Sonnet 5.5) | Fase 2: unidades/densidade, ingredientes preparados (D8), estoque com movimentos imutáveis por trigger e custo médio móvel, receitas com sub-receitas/versões/custo ligadas ao `motor/`, perfis dono/funcionário (D10), migrações com RLS, telas mobile-first. Decisões D18, D19. Bug achado e corrigido: exclusão de receita deixava `versao_atual` nula quando recusada | `apps/estoque`, `apps/receitas`, `apps/ingredientes`, `apps/empresas`, `templates/`, `tests/fase2`, `docs/` | Pedido do responsável (prompt 4) | `pytest`: 86 passed (21 motor + 29 isolamento + 36 fase 2) |
| 2026-12-20 | Claude (Sonnet 5.5) | Cookies de CSRF e sessão com nome próprio (`produzfacil_csrf`, `produzfacil_sessao`) | `config/settings/base.py` | 403 de CSRF no cadastro: cookies do localhost são compartilhados entre portas | `pytest`: 50 passed; responsável confirmou o cadastro funcionando após limpar cookies |
| 2026-12-20 | Claude (Sonnet 5.5) | Fase 1: projeto Django, Docker Compose (PostgreSQL 17, papéis owner/app), login e cadastro, Empresa/UsuarioEmpresa, middleware por transação, RLS (ingredientes forçado; empresas/vínculos ligado), função `criar_empresa()`, app Ingredientes, README, `.env.example`, testes de isolamento | `config/`, `apps/`, `templates/`, `tests/isolamento/`, `docker*`, `README.md`, `.env.example`, `requirements.txt` | Pedido do responsável (D9, D10) | `pytest`: 50 passed; `manage.py check` sem problemas; fumaça com `runserver` + curl (cadastro, painel, ingredientes) |
| 2026-12-20 | Claude (Sonnet 5.5) | Motor de cálculo em Python puro (Decimal) com testes escritos antes do código; `.gitignore`; `pyproject.toml`; docs commitados (resolve P-01) | `motor/*`, `tests/motor/test_aceitacao.py`, `pyproject.toml`, `.gitignore` | Pedido do responsável (BUSINESS_RULES §2–§12) | `python -m pytest`: 21 passed (T1–T4, T6–T14 + extras). T5 fica para a fase 1 |
| 2026-12-20 | Claude (Sonnet 5.5) | Criado o `AGENT_HANDOFF.md` e a referência a ele no `CLAUDE.md` | `docs/AGENT_HANDOFF.md`, `CLAUDE.md` | Proteger o projeto na troca de agentes | Leitura dos arquivos |
| 2026-12-20 | Claude (Sonnet 5.5) | Resolvidas as dúvidas/contradições D1–D17; reescritos `BUSINESS_RULES.md` e `DATABASE.md`; ajustes em PRD, ARCHITECTURE, ROADMAP; criado `CLAUDE.md` | `CLAUDE.md`, `docs/*.md` | Segunda rodada do pedido do responsável | Cálculo descartável conferiu T1–T4, T6–T11, T14 (T5, T12, T13 dependem de código) |
| 2026-12-20 | Claude (Sonnet 5.5) | Criados PRD, ARCHITECTURE, DATABASE, BUSINESS_RULES, ROADMAP a partir do `.docx` | `docs/*.md` | Pedido inicial | Conferência dos números do exemplo do `.docx` |

## 7. Pendências, dúvidas e riscos conhecidos

| ID | Item | Responsável | Status |
|---|---|---|---|
| P-01 | Docs sem commit | Omar | Resolvido em 2026-12-20 (commitados) |
| P-02 | T5 (isolamento entre empresas) | Fase 1 | Resolvido: `tests/isolamento` (acesso a ingrediente de outra empresa → 404; RLS recusa leitura/escrita cruzada) |
| P-04 | Restrições de tela do funcionário implementadas (D19). Falta a **tela** de convite de usuários (a função SQL `adicionar_vinculo` já existe) | Fase 6 | Parcial |
| P-07 | Importação por planilha, modelos prontos e fornecedor não foram feitos (embalagem de compra foi, na fase 3) | Antes do piloto | Aberto |
| P-08 | HTMX/Bootstrap por CDN | — | Resolvido (arquivos locais em `static/`) |
| P-09 | Cadastro aberto na internet (qualquer um cria uma fábrica) e sem limite de tentativas de login; fechar cadastro por variável + comando para criar contas antes do piloto | Antes de convidar clientes | Aberto |
| P-05 | Admin do Django não instalado de propósito (RLS); `createsuperuser` não é usado | — | Decisão |
| P-06 | `empresas_usuarioempresa` tem RLS ligado mas não forçado (a função `criar_empresa` roda como dono) | — | Decisão registrada no teste de guarda |
| P-03 | D13 (preços/limites/fundador), D15 (gateway), D16 (datas Django) pendentes de validação | Omar / fase 0 | Aberto |

## 8. Protocolo de saída (ao terminar a sessão)

1. Rodar os testes disponíveis e anotar o resultado real.
2. Atualizar §1 (estado atual), §6 (log), §7 (pendências) e remover sua trava de §5.
3. Se mudou regra: linha nova em `DECISIONS.md` e doc afetado atualizado.
4. Informar ao responsável: o que mudou, o que **não** foi feito, o que ficou quebrado (se algo) e o próximo passo.
5. Nunca deixar o repositório "meio-migrado": ou conclui, ou reverte **só o que você mesmo criou** (nunca o trabalho de outros) e registra.

## 9. Se algo der errado

- **Arquivo sobrescrito por engano:** não escreva por cima de novo. Recupere pelo Git (`git diff`, `git show HEAD:<arquivo>`, `git reflog`) ou pelo histórico do editor; avise o responsável e registre em §6.
- **Testes de aceitação falhando:** assuma que o código está errado, não o teste (regra 4).
- **Dois agentes editaram a mesma área:** pare, compare os diffs, preserve ambos, peça decisão ao responsável.
- **Dúvida sobre se uma ação é destrutiva:** trate como destrutiva e pergunte.

## 10. Recomendações de blindagem técnica (aplicar quando o responsável aprovar)

- Commitar os docs agora e criar uma tag (ex.: `docs-v1`) como ponto de retorno seguro.
- Proteger `main` (PR obrigatório, sem force-push) assim que houver repositório remoto.
- Hook de pré-commit que bloqueie: alteração em `docs/ProduzFacil Projeto v2.docx`, remoção de linhas de `DECISIONS.md`, alteração em migrações já commitadas e presença de segredos.
- CI rodando `pytest` (incluindo testes de isolamento em PostgreSQL real) em todo PR.
- `CODEOWNERS` marcando P0/P1 para revisão do responsável.
