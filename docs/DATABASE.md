# DATABASE — ProduzFácil

> Fonte: `docs/ProduzFacil Projeto v2.docx` §8 e §10 + decisões de `docs/DECISIONS.md`. O documento original só lista entidades; campos são **propostas** derivadas das regras e podem ser refinadas na implementação.

## 1. Princípios

- PostgreSQL único e compartilhado; `empresa_id` em todas as tabelas de negócio.
- Row-Level Security como segunda barreira; usuário da aplicação não é dono nem superusuário; empresa definida a cada transação.
- Quantidades e dinheiro em `numeric` (Decimal), nunca float; quantidades na unidade base (g, ml, un).
- **Movimento de estoque é imutável** (somente inserção); correção = novo movimento.
- Ordem de produção referencia a **versão** da receita; versão usada nunca é alterada.

## 2. Entidades por versão

| Grupo | V1 | V1.1 | V2 |
|---|---|---|---|
| Acesso | Empresa, Usuario, UsuarioEmpresa | | |
| Cadastro | Ingrediente, UnidadeMedida, ConversaoUnidade, EmbalagemCompra, Fornecedor | | |
| Receitas | Receita, VersaoReceita, ItemReceita | | |
| Estoque | MovimentoEstoque | LoteEstoque, ReservaEstoque | |
| Produção | | OrdemProducao, ConsumoProducao, ProdutoAcabado, CustoAdicional | Encomenda, ItemEncomenda |
| Cobrança | PlanoAssinatura, Assinatura, EventoPagamento | | |

Decisões: UnidadeMedida e ConversaoUnidade não são tabelas (D18). V1 não tem `LoteEstoque` nem `ReservaEstoque` (D2, D3). Não há entidade `Produto`: o produto final é uma `Receita` com preço e margem (D14). Lista de compras e simulações são calculadas na hora, não salvas (D14). Os apps `custos` e `relatorios` só são criados quando tiverem modelo ou tela.

## 3. Campos propostos

**Acesso**
- Empresa: nome, documento (opcional), criada_em.
- Usuario: e-mail (único), senha, nome.
- UsuarioEmpresa: usuario, empresa, perfil (dono | funcionário), ativo. Único por (usuario, empresa). A sessão guarda a **empresa ativa** (D9).

**Cadastro**
- Ingrediente: empresa, nome, unidade_base, estoque_minimo (padrão 0), custo_medio, origem (ingrediente cru, opcional) e rendimento_preparo (ex.: 0,6; obrigatório se houver origem). Ingrediente com origem não tem movimentos de estoque (D8).
- UnidadeMedida: sigla, grandeza (massa | volume | unidade), fator para a base. Global.
- ConversaoUnidade: ingrediente, de, para, fator (necessária para peso↔volume).
- EmbalagemCompra: ingrediente, fornecedor (opcional), tamanho (na unidade base), preço de referência (opcional).
- Fornecedor: empresa, nome, contato.

**Receitas**
- Receita: empresa, nome, tipo (produto final | sub-receita), peso_unitário (produto final), margem_desejada e preço_venda (produto final, margem < 100%), versão_atual.
- VersaoReceita: receita, número, rendimento (unidades por lote; na sub-receita, quantidade produzida), perda_percentual, criada_em. Imutável depois de usada em ordem.
- ItemReceita: versão, ingrediente **ou** sub_receita (exatamente um), quantidade na unidade base. Sem ciclos.

**Estoque**
- MovimentoEstoque: empresa, ingrediente, tipo (compra | ajuste_inventario | consumo_producao | estorno), quantidade (com sinal), custo_unitário (pode ser nulo = pendente, D10), origem (ordem, inventário ou compra), criado_por, criado_em. Sem UPDATE/DELETE.
- LoteEstoque *(V1.1)*: empresa, ingrediente, movimento de entrada, quantidade_restante, validade. Guarda validade e ordem de consumo; não define custo (D3).
- ReservaEstoque *(V1.1)*: empresa, ordem_producao, ingrediente, quantidade, status (ativa | consumida | liberada).

**Produção (V1.1)**
- OrdemProducao: empresa, versão_receita, lotes, rendimento_previsto, rendimento_real (nulo até concluir), status (rascunho | reservada | confirmada | cancelada), data. Produção combinada = várias ordens/itens do mesmo plano.
- ConsumoProducao: ordem, ingrediente, previsto, real, movimento.
- ProdutoAcabado: empresa, receita, quantidade, validade, ordem de origem (estoque congelado).
- CustoAdicional: empresa, receita, tipo (embalagem | gás | mão de obra), valor por unidade ou por lote.

**Encomendas (V2)**
- Encomenda: empresa, cliente, data de entrega, status. ItemEncomenda: encomenda, receita, quantidade. A data de entrega alimenta a prioridade.

**Cobrança**
- PlanoAssinatura: nome, preço, limites (receitas, usuários), recursos. Global (sem empresa_id).
- Assinatura: empresa, plano, status (teste | ativa | inadimplente | somente_leitura | cancelada), fim_do_teste, preço_fundador (sim/não).
- EventoPagamento: id_externo do gateway (**único**), tipo, payload, processado_em.

## 4. Saldo

```
físico     = soma de MovimentoEstoque do ingrediente
reservado  = soma de ReservaEstoque ativas (V1: sempre 0)
disponível = físico − reservado
```

Implementação pode somar na leitura ou manter tabela de saldo atualizada na mesma transação.

## 5. Segurança no banco

- RLS ativa nas tabelas de negócio: `empresa_id` igual à empresa definida na transação (D9). Sem empresa definida → nenhuma linha visível.
- Tabelas globais (PlanoAssinatura, UnidadeMedida): sem RLS, só leitura para a aplicação.
- Migrações rodam com outro usuário de banco, dono das tabelas; o da aplicação não é dono nem superusuário.
- Usuário e UsuarioEmpresa precisam de política própria (login lê o usuário antes de existir empresa ativa).
