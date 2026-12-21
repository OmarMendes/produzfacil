# DECISIONS — ProduzFácil

Registro das dúvidas e contradições do documento `ProduzFacil Projeto v2.docx` e da solução adotada. Os docs PRD, ARCHITECTURE, DATABASE, BUSINESS_RULES e ROADMAP já refletem estas decisões. Mudar uma decisão exige atualizar o doc afetado.

| ID | Problema | Decisão | Onde se aplica |
|---|---|---|---|
| D1 | "Prioridade por entrega" exigia pedidos, só existentes na V2 | Na V1, prioridade = ordem dada pelo usuário aos produtos (data de entrega opcional só reordena). Na V2 vem da encomenda | BUSINESS_RULES §8 |
| D2 | `reservado` e reservas na V1, mas reserva só nasce na ordem (V1.1) | `ReservaEstoque` entra na V1.1. Na V1 reservado = 0; a tela mostra a coluna só quando houver reserva | DATABASE, BUSINESS_RULES §2 |
| D3 | Custo médio (V1) x lotes (V1.1) | Custo médio móvel por ingrediente sempre. Lotes (V1.1) só cuidam de validade e ordem de consumo | DATABASE, BUSINESS_RULES §7 |
| D4 | Planos incoerentes com as versões | Ver PRD §9: limites e recursos por plano definidos; no piloto tudo liberado | PRD §9 |
| D5 | Estoque mínimo entrava em `falta`, não em capacidade | Mínimo é alerta de reposição. Produção o ignora; lista de compras o soma (opção "repor mínimo", padrão ligada) | BUSINESS_RULES §2 |
| D6 | "IA" fora do escopo x sugestão por histórico (V2) | A sugestão é estatística simples (média das últimas ordens/encomendas), sem IA | PRD §4 |
| D7 | Perda x rendimento real (risco de contar duas vezes) | Perda = previsão por versão de receita sobre as unidades. Aparas ficam no rendimento do preparo. Sistema sugere ajuste pela média das últimas 5 ordens, sem aplicar sozinho | BUSINESS_RULES §3 |
| D8 | Cru x desfiado: onde fica o estoque | Estoque só do item comprado. Preparado aponta para a origem + rendimento, sem estoque próprio. Item comprado já pronto é ingrediente simples | BUSINESS_RULES §4, DATABASE |
| D9 | Usuário em várias empresas e RLS | Sessão tem empresa ativa; middleware define a empresa na transação; tarefas assíncronas recebem `empresa_id` explícito; sem empresa → nenhuma linha | ARCHITECTURE §4, DATABASE §5 |
| D10 | Funcionário x custos | Funcionário não vê custo, preço, margem nem valores. Registra entradas só com quantidade; custo fica pendente e o dono completa | BUSINESS_RULES §7, PRD §3 |
| D11 | Arredondamento do proporcional | `piso(lotes × fator)`, sempre viável; botão "aproveitar sobras" completa por prioridade; edição manual livre | BUSINESS_RULES §8 |
| D12 | Margem sobre preço ou custo | Sobre o preço: `preço = custo ÷ (1 − margem)` | BUSINESS_RULES §10 |
| D13 | Limites de plano, preço de fundador, fim do teste | Ver PRD §9 (hipóteses a validar na fase 0) | PRD §9 |
| D14 | Entidades ausentes | Sem entidade Produto (a Receita carrega preço/margem). Compras e simulação calculadas na hora. Criadas: CustoAdicional (V1.1), Encomenda e ItemEncomenda (V2) | DATABASE §2 |
| D15 | Gateway não escolhido | Camada de pagamento atrás de uma interface própria. Escolha na fase 6 por: Pix Automático, webhook assinado, taxa e suporte a assinatura recorrente. Asaas é o primeiro candidato a avaliar (não verificado nesta análise) | ARCHITECTURE §5, ROADMAP fase 6 |
| D16 | Datas e concorrência não revalidadas | Cronograma Django é derivado do ciclo de 2 anos entre LTS (5.2 → 6.2, abril de 2027); conferir no site do Django antes de migrar. Concorrência e preços são revalidados na fase 0 | ROADMAP |
| D17 | "Estudo de novembro" fora do repositório | Sem dependência: o v2 é autossuficiente | — |
| D18 | Entidades UnidadeMedida e ConversaoUnidade do DATABASE.md | Não viram tabelas. As unidades (g, kg, mg, ml, L, un, dz) ficam no `motor/unidades.py`; a conversão peso↔volume usa o campo `densidade` (g por ml) do Ingrediente. Embalagem de compra e Fornecedor ficam para a fase 3 (lista de compras). Substitui o desenho de DATABASE.md §3 nesses pontos | DATABASE |
| D19 | Perfis e custo pendente na fase 2 | Funcionário: vê ingredientes, receitas (sem custos) e estoque; registra compra (sem valor) e contagem; **não** cria/edita ingredientes nem receitas. Dono faz tudo. Compra sem valor fica "pendente"; ao dono informar o valor, o custo médio é recalculado como se a compra entrasse naquele momento (aproximação). A única alteração permitida em um movimento é preencher esse custo (trigger no banco). Cada "nova versão" de receita copia a anterior; edição de itens vale para a versão atual | BUSINESS_RULES §7, PRD §3 |
| D20 | Qual embalagem a lista de compras usa se houver várias | A **primeira cadastrada** para o ingrediente. Sem embalagem, usa a quantidade exata. O custo estimado usa o preço da embalagem; sem preço, o custo médio × quantidade; se faltar os dois, o total sai "parcial" | BUSINESS_RULES §9 |
| D21 | Simulador e compras sem persistência (reforça D14) | O estado fica na URL (`?q_<id>=meta&p_<id>=ordem&sem_perda=1&sem_minimo=1`): dá para recarregar e compartilhar o link. Opção "Simular sem perda" existe para reproduzir os exemplos do documento. Prioridade = ordem digitada (D1). O HTMX vem de CDN (unpkg) por enquanto; em produção deve ser servido por nós (pendência P-08) | PRD §7 |
