# PRD — ProduzFácil

> Fonte: `docs/ProduzFacil Projeto v2.docx` (dezembro de 2026). Onde o documento é omisso, o texto marca **[A DEFINIR]**. As dúvidas estão consolidadas no relatório final da conversa.

## 1. Visão

Planejador de produção simples para pequenos fabricantes de salgados (coxinha, quibe, pastel, risole). Evolui de uma calculadora para uma rotina de pedidos, produção e compras.

**Mensagem comercial:** "Saiba quantos salgados você consegue fabricar, o que precisa comprar e quanto vai lucrar antes de começar a produção."

## 2. Problema e perguntas centrais

O produto responde a três perguntas:

1. Quanto consigo produzir com o que tenho no estoque?
2. Quanto preciso comprar para produzir determinada quantidade?
3. Quanto custa cada unidade e qual deve ser o preço de venda?

## 3. Público-alvo

Pequenos fabricantes de salgados, com poucos funcionários, que hoje calculam à mão. Perfis de usuário:

| Perfil | Acesso |
|---|---|
| Dono | Tudo, inclusive custos e margens |
| Funcionário | Operação e contagem de estoque; **não vê custo, preço, margem nem valores de compra**. Registra entradas só com quantidade; o dono completa o custo (D10) |

## 4. Fora de escopo (primeira versão)

PDV, emissão fiscal, delivery e IA. A "sugestão de produção pelo histórico" (V2) é estatística simples (média das últimas ordens), não IA (D6).

## 5. Princípios de produto

- Pensado primeiro para o celular: botões grandes, poucos campos por tela, palavras da cozinha.
- Poucas telas; especializado em salgados, não um ERP.
- Simular nunca baixa estoque.
- Cadastro inicial assistido (modelos prontos e importação por planilha), porque cadastrar receitas dá trabalho.

## 6. Escopo funcional por versão

### Versão 1 — Piloto
- **Primeiros passos guiados:** modelos de coxinha, quibe, pastel e risole editáveis; importação de ingredientes por planilha.
- **Receitas:** sub-receitas (massa, recheio, empanamento), rendimento, peso unitário, perdas e versões.
- **Estoque:** compras, ajustes de inventário, unidades e conversões, custo médio móvel, estoque mínimo (alerta de reposição). Sem reservas nem lotes nesta versão (D2, D3).
- **Simulador:** um ou vários produtos (vários, conforme o plano), ingrediente limitante, meta de produção; em falta, saída por prioridade (ordem escolhida pelo usuário) ou proporcional com "aproveitar sobras" (D1, D11).
- **Lista de compras:** consolidada, arredondada por embalagem, com custo estimado e envio como texto para WhatsApp.
- **Custo por unidade e preço sugerido** a partir da margem desejada.

### Versão 1.1 — Rotina da fábrica
- Ordem de produção com reserva de insumos e ficha para imprimir.
- Registro do rendimento real e comparação com o previsto.
- Lotes com validade, consumo do que vence primeiro (FEFO) e estoque de salgados congelados.
- Embalagem, gás e mão de obra no custo.

### Versão 2 — Crescimento
- Agenda de encomendas que gera o plano de produção, descontando o congelado.
- Rótulos e tabela nutricional a partir da receita.
- Sugestão de produção pelo histórico e API (Django REST Framework).

## 7. Telas principais

| Tela | Conteúdo |
|---|---|
| Painel | O que dá para produzir hoje, o que está acabando, o que produzir |
| Receitas | Ficha técnica, sub-receitas, custo atualizado |
| Estoque | Saldo disponível, reservado, histórico de movimentos |
| Simulador | Quantidades por produto; resultado atualizado na própria página (HTMX) |
| Compras | Faltas por ingrediente, embalagens, valor |

## 8. Requisitos não funcionais

- Isolamento rigoroso entre empresas (ver ARCHITECTURE.md).
- LGPD: coletar o mínimo, política de privacidade, exportar e excluir dados.
- Cálculo exato (Decimal) e testado isoladamente.
- Backup diário fora da VPS, restauração testada mensalmente.
- Alerta quando o site cair; registro de erros.

## 9. Monetização

| Plano | R$/mês | Limites | Recursos |
|---|---|---|---|
| Inicial | 29,90 | 20 receitas, 1 usuário | Simulador de **um produto por vez**, lista de compras, custo e preço sugerido |
| Profissional | 59,90 | 100 receitas, 3 usuários | Simulador com **vários produtos**, ordem de produção, rendimento real, lotes e custos adicionais (V1.1) |
| Negócio | 99,90 | Receitas ilimitadas, 10 usuários | "Produção combinada" (ordem única com vários produtos), relatórios avançados, encomendas (V2) |

- Preços e limites são **hipóteses** a validar na fase 0 (D4, D13).
- Durante o piloto, todos os recursos ficam liberados.
- 14 dias grátis, sem cartão. Ao fim do teste sem assinatura a conta fica **somente leitura** (com exportação) por 90 dias e depois os dados são excluídos, com aviso prévio por e-mail.
- **Preço de fundador:** 30% de desconto vitalício, enquanto a assinatura estiver ativa, para os 10 primeiros clientes, em troca de retorno frequente.
- Referência: 100 assinantes a R$ 59,90 = R$ 5.990/mês de receita bruta teórica (sem impostos, taxas, inadimplência, cancelamentos ou despesas).
- Cobrança por gateway brasileiro com Pix e Pix Automático.

## 10. Concorrência (não revalidada desde novembro)

COZIQ (direto: ficha técnica, estoque, ordens de produção), PrecifiCerto (direto: receitas, custos, preço), Menu Control (fichas e custos), Saipos (indireto forte), Craftybase (referência internacional).

**Hipótese a validar:** o pequeno produtor prefere ferramenta especializada, com poucas telas, a um ERP.

## 11. Critérios de sucesso

- Validação: 5 a 10 entrevistas e 3 interessados em pagar.
- Piloto: 3 clientes usando em produção real.
- Venda: assinatura funcionando, backup testado, página de vendas.
- Testes de aceitação do motor de cálculo passando (ver BUSINESS_RULES.md).

## 12. Riscos

| Risco | Mitigação |
|---|---|
| Cadastrar receitas dá trabalho | Modelos prontos e primeiro cadastro assistido |
| Estoque do sistema difere do real | Contagem rápida pelo celular e ajuste simples |
| Concorrência alta | Foco em salgados e poucas telas |
| Escopo crescer demais | Nada da v1.1 antes do piloto |
