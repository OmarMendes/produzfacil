# ROADMAP — ProduzFácil

> Fonte: `docs/ProduzFacil Projeto v2.docx`, seções 5, 12 e 14. Estimativas para **um desenvolvedor com apoio de IA, sem dedicação integral garantida**.

## Fases

| Fase | Semanas | Pronto quando |
|---|---|---|
| 0. Validação | 1–2 | 5 a 10 entrevistas e 3 interessados em pagar |
| 1. Fundação | 1–2 | Login, empresas e testes de isolamento passando |
| 2. Receitas e estoque | 2–3 | Cliente cadastra uma receita real com sub-receitas |
| 3. Simulador e compras | 2–3 | Testes de aceitação passando |
| 4. Piloto | 2 | 3 clientes usando em produção real |
| 5. Rotina da fábrica | 2–3 | Ordem de produção e rendimento real |
| 6. Venda | 2–4 | Assinatura, backup testado e página de vendas |

**Total: 12 a 19 semanas** (o estudo anterior estimava 9 a 15; a diferença vem de validação, piloto e mais regras). O piloto começa entre a **7ª e a 11ª semana**.

## Conteúdo de cada fase (derivado das versões)

- **0 Validação:** entrevistas com produtores; **revalidar concorrentes e testar preços, limites de plano e preço de fundador** (D13, D16); em paralelo, iniciar o motor de cálculo com os testes T1–T14.
- **1 Fundação:** projeto Django, settings por ambiente, Docker Compose, contas/empresas, filtro central por empresa, RLS, testes de acesso cruzado.
- **2 Receitas e estoque:** ingredientes, unidades e conversões, embalagens, receitas com sub-receitas e versões, compras, ajustes, custo médio, estoque mínimo, importação por planilha, modelos (coxinha, quibe, pastel, risole).
- **3 Simulador e compras:** simulador (um e vários produtos, limitante, meta), lista de compras com embalagens, custo e texto WhatsApp, custo por unidade e preço sugerido, painel.
- **4 Piloto:** versão 1 em uso real; coletar retorno; **nada da v1.1 antes do piloto**.
- **5 Rotina da fábrica (v1.1):** ordem de produção com reserva, ficha para imprimir (WeasyPrint), rendimento real vs previsto, lotes com validade, congelados, custos adicionais.
- **6 Venda:** planos, assinatura, escolha do gateway (D15) com Pix/Pix Automático e webhook, 14 dias grátis, preço de fundador (10 primeiros), LGPD (política, exportar, excluir), monitoramento, restauração testada, página de vendas.

## Critério para avançar

Cada fase só é encerrada quando seu "pronto quando" é cumprido. Se a validação (fase 0) não atingir 3 interessados em pagar, reavaliar o produto antes de investir na fundação.

## Depois (Versão 2 — crescimento)

Agenda de encomendas que gera plano de produção descontando congelados; rótulos e tabela nutricional; sugestão de produção pelo histórico; API REST.

## Marcos técnicos

- Migração para Django 6.2 LTS prevista para abril de 2027 (5.2 LTS tem suporte de segurança até abril de 2028); confirmar as datas no site do Django antes de planejar.
- Teste de restauração de backup mensal a partir da venda.
- Preços e concorrência devem ser revalidados na fase 0.
