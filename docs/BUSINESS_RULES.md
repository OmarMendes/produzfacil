# BUSINESS_RULES — ProduzFácil

> Fonte: `docs/ProduzFacil Projeto v2.docx` + decisões de `docs/DECISIONS.md` (D1–D17). Este é o contrato do motor de cálculo (`motor/`). Os cenários da §12 foram conferidos numericamente antes de entrarem aqui.

## 1. Convenções

- Tudo em `Decimal`; `piso` = arredondar para baixo, `teto` = para cima.
- Quantidades convertidas para unidade base (g, ml, unidade) antes de calcular.
- `perda` é fração (5% = 0,05); `rendimento` = unidades boas por lote sem perda.

## 2. Fórmulas

```
disponivel      = estoque_fisico - reservado
lotes_possiveis = piso( menor( disponivel / consumo_por_lote ) )   # menor entre ingredientes
unidades_boas   = piso( lotes × rendimento × (1 - perda) )

lotes_da_meta   = teto( meta / (rendimento × (1 - perda)) )
necessario      = lotes_da_meta × consumo_por_lote
falta           = maior(0, necessario - disponivel)                 # produção (D5)
compra_ingr     = maior(0, necessario + estoque_minimo - disponivel) # lista de compras, com "repor mínimo" ligado
embalagens      = teto( compra / tamanho_da_embalagem )
```

- O ingrediente com menor razão `disponivel / consumo_por_lote` é o **limitante**.
- **Estoque mínimo é alerta de reposição, não reserva (D5):** capacidade e falta de produção o ignoram; a lista de compras o soma quando a opção "repor estoque mínimo" está ligada (padrão: ligada). Com mínimo = 0 as duas fórmulas coincidem.
- Na V1 `reservado` é sempre 0; reservas existem a partir da V1.1 (D2).

## 3. Perda e rendimento (D7)

- **Perda de produção** é um percentual por versão de receita, aplicado às unidades produzidas. É a *previsão* da diferença entre o rendimento nominal e o real.
- Aparas e desperdício de ingrediente (ex.: ossos do frango) **não** entram em `perda`: ficam no rendimento do preparo cru→pronto (§4). Assim nenhuma perda é contada duas vezes.
- Na V1.1, a ordem guarda rendimento previsto e real. Ao concluir, o sistema **sugere** (nunca aplica sozinho) novo percentual de perda, com a média das últimas 5 ordens da receita.

## 4. Cru e preparado (D8)

- O estoque é do item **comprado** (cru). Um ingrediente "preparado" (ex.: frango desfiado) aponta para o ingrediente de origem e um rendimento medido na cozinha, e **não tem estoque próprio**.
- `cru_necessário = preparado_necessário / rendimento_do_preparo`. Ex.: rendimento 0,6 → 6 kg desfiados = 10 kg crus.
- Quem comprar o item já preparado cadastra-o como ingrediente simples, sem origem (é o caso da receita ilustrativa, com 9 kg de frango desfiado em estoque).

## 5. Sub-receitas

- Expandidas até ingredientes básicos; receita que dependa dela mesma (direta ou indireta) é **recusada** ao salvar.
- Sub-receita tem rendimento próprio (ex.: massa rende 12 kg); o item da receita pede uma quantidade dela.

## 6. Unidades

- Converter tudo para unidade base (g, ml ou unidade).
- Peso ↔ volume **somente** com fator cadastrado; sem fator, erro explícito.

## 7. Estoque

- **Simular não baixa estoque.** Ordem de produção **reserva** (V1.1); **confirmação baixa**.
- Movimento nunca é apagado; correção é novo movimento (estorno/ajuste).
- Custo: **custo médio móvel por ingrediente** (D3), atualizado a cada compra. Na V1.1 os lotes controlam apenas validade e ordem de consumo (vence primeiro), não o custo.
- Funcionário registra entradas só com quantidade; o custo fica "pendente" e o dono o completa; até lá vale o último custo médio (D10).
- Rendimento real pode diferir do previsto (100 previstas, 94 reais): guardar os dois.
- A ordem guarda a **versão da receita** usada; editar a receita cria nova versão sem alterar ordens passadas.

## 8. Vários produtos (D1, D11)

Soma-se o consumo de cada ingrediente em todos os produtos (em lotes inteiros). Se faltar algo, mostram-se as faltas e duas saídas:

- **Por prioridade:** atende os produtos na ordem de prioridade, lote a lote, até onde o estoque permitir. Na V1 a prioridade é a **ordem que o usuário dá aos produtos** na tela (com data de entrega opcional, que apenas reordena). Na V2 vem da data da encomenda.
- **Proporcional:** `fator = menor(1, menor( disponivel / necessario_total ))`; cada produto recebe `piso(lotes_desejados × fator)` lotes.
  - Fica sempre viável, mas pode sobrar insumo. O botão **"Aproveitar sobras"** adiciona lotes, na ordem de prioridade, enquanto couber e sem ultrapassar o desejado. O usuário ainda pode editar à mão.

Exemplo (conferido): 300 coxinhas (3 lotes) + 200 risoles (2 lotes). Fator 0,8 → proporcional 2 + 1 lotes (**200 coxinhas e 100 risoles**); com "aproveitar sobras": 3 + 1 (**300 e 100**). Por prioridade com coxinha primeiro: também 3 + 1.

## 9. Compra em embalagens

Compra arredondada para cima ao tamanho da embalagem (falta de 2 kg, saco de 5 kg → 1 saco). Lista consolidada: faltas, embalagens, custo estimado e texto para WhatsApp. Sem embalagem cadastrada, usa a quantidade exata. Funcionário não vê valores.

## 10. Custo e preço (D12)

- `custo_unitario = soma(quantidade × custo_medio) ÷ unidades_boas` (já considera a perda).
- **Margem sobre o preço de venda:** `preco = custo ÷ (1 − margem)`. Ex.: custo 3,00 e margem 40% → 5,00. Margem deve ser < 100%.
- V1.1: embalagem, gás e mão de obra somam ao custo por unidade.

## 11. Acesso e planos (D10, D13)

- Funcionário não vê custos, preços, margens nem valores de compra.
- Limites dos planos e período de teste: ver PRD §9.
- Cobrança confirmada só pelo webhook, validado e processado uma única vez.

## 12. Testes de aceitação

**Receita ilustrativa:** coxinha de frango, lote de 100 unidades de 80 g (frango já desfiado, ver §4).

| Ingrediente | Por lote | Estoque | Lotes possíveis |
|---|---|---|---|
| Farinha de trigo | 2 kg | 8 kg | 4 |
| Frango desfiado | 3 kg | 9 kg | 3 (limita) |
| Leite | 1 L | 5 L | 5 |
| Margarina | 300 g | 2 kg | 6,7 |
| Farinha de rosca | 1 kg | 4 kg | 4 |

Risole (lote de 100): farinha 2 kg, leite 1,5 L, margarina 200 g, rosca 1 kg; presunto e queijo suficientes.

| # | Cenário | Resultado esperado |
|---|---|---|
| T1 | Capacidade, sem perda | 300, limitada pelo frango |
| T2 | Capacidade, perda 5% | 285 |
| T3 | Meta 500, sem perda (5 lotes) | Faltam farinha 2 kg, frango 6 kg, rosca 1 kg; leite e margarina nada |
| T4 | Meta 500, perda 5% | 6 lotes; faltam farinha 4 kg, frango 9 kg, leite 1 L, rosca 2 kg; margarina nada |
| T5 | Usuário de outra empresa abre a receita | Acesso negado |
| T6 | Embalagem: falta 2 kg, saco de 5 kg | 1 saco |
| T7 | Cru→preparado: 6 kg desfiados, rendimento 0,6 | 10 kg crus |
| T8 | Meta 500 com perda 5% e farinha de trigo com mínimo de 1 kg | Falta de produção 4 kg; compra com "repor mínimo" 5 kg |
| T9 | 3 lotes de coxinha + 2 de risole, proporcional | Fator 0,8; 2 + 1 lotes (200 e 100) |
| T10 | T9 com "aproveitar sobras" | 3 + 1 lotes (300 e 100) |
| T11 | T9 por prioridade (coxinha primeiro) | 3 + 1 lotes |
| T12 | Sub-receita que referencia a si mesma | Recusada ao salvar |
| T13 | Peso→volume sem fator cadastrado | Erro explícito |
| T14 | Custo 3,00, margem 40% | Preço sugerido 5,00 |

T1–T4, T6–T11 e T14 foram verificados numericamente com um cálculo descartável fora do repositório; T5, T12 e T13 dependem da implementação.
