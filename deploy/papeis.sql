-- Papéis e banco do ProduzFácil no PostgreSQL do Easypanel.
-- Rode UMA vez, como o usuário administrador do serviço (normalmente "postgres"), no Shell > psql:
--   psql -U postgres -d postgres -v owner_pw='SENHA_DO_DONO' -v app_pw='SENHA_DA_APLICACAO' -f /tmp/papeis.sql
-- (o passo a passo em docs/DEPLOY_EASYPANEL.md mostra como criar o arquivo /tmp/papeis.sql)
--
-- owner: dono das tabelas; só roda migrações (digitado na hora, não fica nas variáveis do app).
-- app:   usado pelo Django em execução; NÃO é dono nem superusuário e não ignora o RLS.
\set ON_ERROR_STOP on

CREATE ROLE produzfacil_owner LOGIN PASSWORD :'owner_pw' NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
CREATE ROLE produzfacil_app   LOGIN PASSWORD :'app_pw'   NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;

CREATE DATABASE produzfacil OWNER produzfacil_owner;
REVOKE ALL ON DATABASE produzfacil FROM PUBLIC;
GRANT CONNECT ON DATABASE produzfacil TO produzfacil_app;

-- Conferência: as duas linhas devem mostrar rolsuper = f e rolbypassrls = f.
SELECT rolname, rolsuper, rolbypassrls FROM pg_roles WHERE rolname LIKE 'produzfacil_%' ORDER BY 1;
