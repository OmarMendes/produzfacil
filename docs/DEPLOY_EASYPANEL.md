# Deploy no Easypanel (VPS)

Endereço de produção: **https://produzfacil.omsn8n.com.br** (troque nos passos se escolher outro subdomínio).

> **Verificado:** a imagem Docker (Python 3.13) construiu; o contêiner respondeu com as configurações de produção; a suíte inteira passou no Python 3.13; o backup e a restauração de teste funcionaram contra um PostgreSQL local.
> **Não verificado (depende da sua VPS/painel):** os cliques no Easypanel (os nomes dos botões foram lidos na documentação do Easypanel e podem variar um pouco na sua versão 2.42), o envio para o Google Drive com `rclone` e o certificado HTTPS do seu domínio.

## Visão geral

```
Internet ──HTTPS──> Traefik (Easypanel) ──> serviço "app" (Django + gunicorn, porta 8000)
                                                   │ rede interna do projeto
                                                   └──> serviço "db" (PostgreSQL 17) — sem porta pública
```

- Projeto novo `produzfacil` no Easypanel, **separado do `curso-n8n`**. Não reaproveite nenhum Postgres/Redis do curso: o isolamento por empresa exige papéis próprios.
- O Caddy do desenho original não é usado: o Traefik do Easypanel já cuida do HTTPS.
- Memória: o app usa ~100 MB (2 processos) e o PostgreSQL ~100–150 MB. Cabe nos 600 MB livres, mas sem folga grande. Veja "Limites de memória".

## 1. DNS (você, no painel do seu domínio)
1. Crie um registro **A**: nome `produzfacil` (resulta em `produzfacil.omsn8n.com.br`), valor = **IP da VPS** (o mesmo do `omsn8n.com.br`/n8n).
2. Se o domínio passa pelo **Cloudflare**, deixe esse registro como **"Somente DNS" (nuvem cinza)**, ou o certificado do Easypanel pode falhar.
3. Confira: `nslookup produzfacil.omsn8n.com.br` deve devolver o IP da VPS.

## 2. Projeto e PostgreSQL no Easypanel
1. **Projects → Create** `produzfacil`.
2. Dentro dele: **New Service → Postgres**.
   - Nome do serviço: `db`.
   - Senha: deixe o Easypanel gerar (é a do administrador; guarde no seu gerenciador de senhas).
   - Imagem (Advanced): `postgres:17`.
   - Database: pode ser qualquer nome (ex.: `inicial`); o script do passo 3 cria o banco `produzfacil`.
3. Abra a aba **Credentials** do serviço e **anote o "host interno"** (o nome pelo qual o app o alcança). Porta 5432. **Não** ative "Expose": o banco não pode ficar público.

## 3. Criar os papéis e o banco (uma vez)
No serviço `db`, abra o **Shell** (bash). Substitua `SENHA_DO_DONO` e `SENHA_DA_APP` por duas senhas **diferentes e fortes** (sem aspas simples dentro delas) e cole tudo de uma vez:

```bash
cat > /tmp/papeis.sql <<'SQL'
\set ON_ERROR_STOP on
CREATE ROLE produzfacil_owner LOGIN PASSWORD :'owner_pw' NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
CREATE ROLE produzfacil_app   LOGIN PASSWORD :'app_pw'   NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
CREATE DATABASE produzfacil OWNER produzfacil_owner;
REVOKE ALL ON DATABASE produzfacil FROM PUBLIC;
GRANT CONNECT ON DATABASE produzfacil TO produzfacil_app;
SELECT rolname, rolsuper, rolbypassrls FROM pg_roles WHERE rolname LIKE 'produzfacil_%' ORDER BY 1;
SQL
psql -U "$POSTGRES_USER" -d postgres -v owner_pw='SENHA_DO_DONO' -v app_pw='SENHA_DA_APP' -f /tmp/papeis.sql
rm /tmp/papeis.sql
```

Conferência: as duas linhas finais devem mostrar `rolsuper = f` e `rolbypassrls = f`. (O mesmo SQL está em `deploy/papeis.sql`.) Se `$POSTGRES_USER` vier vazio no Shell, use `-U postgres`. Confirme também que esse usuário administrador é superusuário (`\du`): o backup precisa dele.

## 4. Serviço do app
1. **New Service → App**, nome `app`.
2. **Source → GitHub**: repositório `OmarMendes/produzfacil`, branch `main`, **Build Path** `/`. (Repositório público: não precisa de token.)
3. **Build → Dockerfile** (o arquivo `Dockerfile` na raiz).
4. **Environment** (modelo em `deploy/env.producao.example`):
   - `DJANGO_SETTINGS_MODULE=config.settings.producao`
   - `DJANGO_SECRET_KEY` = chave aleatória longa (gere com `python -c "import secrets; print(secrets.token_urlsafe(64))"`)
   - `DJANGO_ALLOWED_HOSTS=produzfacil.omsn8n.com.br`
   - `DJANGO_CSRF_ORIGINS=https://produzfacil.omsn8n.com.br`
   - `DJANGO_HSTS_SECONDS=86400`
   - `DB_HOST` = host interno copiado no passo 2 · `DB_PORT=5432` · `DB_NAME=produzfacil`
   - `DB_APP_USER=produzfacil_app` · `DB_APP_PASSWORD` = a `SENHA_DA_APP`
   - `WEB_CONCURRENCY=2`
   - **Não** coloque `DB_OWNER_*` aqui (a senha do dono só é digitada ao migrar).
5. **Domains**: adicione `produzfacil.omsn8n.com.br`, HTTPS ligado, **target port 8000**, marque como principal.
6. **Resources** (opcional, recomendado): limite de memória do app em **350 MB**.
7. **Deploy**. Acompanhe em **Logs**: deve aparecer `Listening at: http://0.0.0.0:8000` e dois `Booting worker`.

## 5. Criar as tabelas (migração)
No serviço `app`, abra o **Shell** e rode (troque a senha pela do `produzfacil_owner`):

```bash
DB_OWNER_USER=produzfacil_owner DB_OWNER_PASSWORD='SENHA_DO_DONO' python manage.py migrate --database=owner
```

Deve terminar com `OK` em todas as migrações. Repita este comando **a cada deploy que traga migração nova**. O processo do app nunca recebe a senha do dono. Depois reinicie o `app` se ele estiver reclamando de tabelas ausentes.

## 6. Primeiro acesso e conferências
1. Abra https://produzfacil.omsn8n.com.br/saude/ → deve mostrar `ok`.
2. Abra `/` → tela de entrar, com cadeado do navegador.
3. **Cadastre sua fábrica** pelo site (o primeiro cadastro é o seu). Teste ingrediente → compra → receita → simulador.
4. Teste o isolamento: janela anônima, outra conta, e confirme que nada da primeira aparece.
5. Se tudo estiver bem, suba `DJANGO_HSTS_SECONDS` para `31536000` e faça Deploy.

> **Cadastro aberto:** hoje qualquer pessoa que achar o endereço pode criar uma conta (e uma "fábrica"). Para o piloto, o ideal é fechar o cadastro e criar as contas dos clientes por você. Isso ainda não está implementado (pendência P-09).

## 7. Atualizar a versão
1. `git push` para o `main` (depois de rodar os testes).
2. No Easypanel: serviço `app` → **Deploy** (ou ative o deploy automático por webhook do GitHub).
3. Se o commit trouxe migração: passo 5 de novo.
4. Confira `/saude/` e os Logs.

## 8. Backup diário no Google Drive
Roda no **host** da VPS (não no Easypanel), por cron. O backup usa o administrador do Postgres porque as tabelas têm Row-Level Security forçado: um dump feito por usuário comum pode sair incompleto.

**Uma vez só, por SSH na VPS** (a partir da pasta onde você clonar o repositório):
1. Instalar: `curl https://rclone.org/install.sh | sudo bash` (ou o pacote da sua distribuição).
2. Autorizar o Google Drive. Como a VPS não tem navegador: no **seu PC** instale o rclone, rode `rclone authorize "drive"`, faça login no Google na janela que abrir e copie o código que ele imprime. Na VPS, rode `rclone config` → `n` (novo) → nome `gdrive` → tipo `drive` → deixe client id/secret em branco → escopo `drive.file` → quando perguntar "Use auto config?" responda **n** e cole o código do PC.
3. Teste: `rclone mkdir gdrive:ProduzFacil-backups && rclone lsd gdrive:`.
4. Clonar o repositório na VPS (`git clone https://github.com/OmarMendes/produzfacil.git`) e torná-lo executável: `chmod +x deploy/*.sh`.
5. Descobrir o nome do contêiner do Postgres: `docker ps --format '{{.Names}}' | grep -i produzfacil`. O script procura por `produzfacil` + `db`/`postgres`; se o nome for diferente, ajuste `PG_CONTAINER_FILTER`.
6. Primeira execução manual: `sudo PG_ADMIN_USER=postgres deploy/backup.sh` e confira que o arquivo apareceu no Drive.
7. Agendar (`sudo crontab -e`), todo dia às 3h:
   ```
   0 3 * * * PG_ADMIN_USER=postgres /caminho/do/repo/deploy/backup.sh >> /var/log/produzfacil-backup.log 2>&1
   ```
Retenção: 3 dias na VPS e 30 dias no Drive (ajustáveis por variáveis no topo do script).

**Teste de restauração, todo mês:** baixe um `.dump` do Drive e rode `deploy/restaurar_teste.sh arquivo.dump`. Ele restaura num banco **temporário**, mostra as contagens (empresas, usuários, movimentos, receitas) e apaga o temporário. Nunca restaura sobre o banco real. Uma restauração real (desastre) só deve ser feita com você acompanhando.

> Atenção: o Google Drive passa a guardar dados de clientes (nomes, e-mails, estoque). Use uma conta sua com verificação em duas etapas e não compartilhe a pasta. A LGPD pede que isso conste na política de privacidade.

## 9. Limites de memória (1,7 GB no total)
- Antes do deploy, no painel, veja a memória livre. Se passar de ~80%, pare serviços do curso de n8n que você não usa (por exemplo `evolution-api` e `n8n-runner`).
- Com `WEB_CONCURRENCY=2` o app usa ~100 MB; use `1` se faltar memória.
- Se aparecer `OOM`/reinícios nos Logs, o caminho seguro é aumentar o plano da VPS.

## 10. Alerta de queda e erros
- Healthcheck do contêiner: o `Dockerfile` já chama `/saude/` a cada 30 s.
- Para ser avisado quando o site cair, use um monitor externo gratuito (por exemplo UptimeRobot) apontando para `https://produzfacil.omsn8n.com.br/saude/`, com alerta por e-mail.
- Erros do Django (500) saem nos **Logs** do serviço `app`.

## Se algo der errado
| Sintoma | Causa provável |
|---|---|
| 400 "Bad Request" ao abrir o site | `DJANGO_ALLOWED_HOSTS` não tem exatamente o domínio |
| 403 ao enviar qualquer formulário | `DJANGO_CSRF_ORIGINS` sem `https://` ou com domínio diferente |
| Tela de erro 500 e "relation does not exist" nos Logs | migração (passo 5) não rodou |
| `/saude/` devolve 503 | app não alcança o banco: confira `DB_HOST`, `DB_APP_*` e se o serviço `db` está no ar |
| Certificado inválido | DNS ainda não propagou, ou Cloudflare com proxy ligado |
| `permission denied for table` | migração rodou como usuário errado; use `--database=owner` com a senha do dono |
