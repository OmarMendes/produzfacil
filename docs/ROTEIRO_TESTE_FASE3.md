# Roteiro de 10 minutos — fase 3 (coxinha do documento)

Pré-requisitos: Docker Desktop aberto, `docker compose up -d`, `.venv\Scripts\Activate.ps1`, `python manage.py migrate --database=owner`, `python manage.py runserver`, e internet (o HTMX vem de um CDN). Abra http://127.0.0.1:8000/.

Os preços do exemplo são inventados; só o estoque e a receita vêm do documento.

## 1. Preparar (2 min)
1. Em **Cadastre sua fábrica**, crie uma conta (use um e-mail que você lembre).
2. Em outro terminal, na pasta do projeto: `python manage.py carregar_exemplo seu@email.com`. Ele cria os ingredientes, o estoque (8 kg de farinha, 9 kg de frango desfiado, 5 L de leite, 2 kg de margarina, 4 kg de rosca), as embalagens e as receitas **Coxinha de frango** e **Risole**.
3. Recarregue a página e abra **Simulador**.

## 2. Quanto dá para produzir (1 min)
- Coxinha: **285**, "limitado por Frango desfiado", com "sem perda seriam 300".
- Marque **Simular sem perda**: Coxinha **300**.

## 3. Meta de 500 coxinhas (2 min)
Desmarque "sem perda" e digite **500** em Coxinha (o resultado aparece sozinho, sem botão).
- **6 lotes**. Faltam: farinha de trigo **4 kg**, frango desfiado **9 kg**, leite **1 L**, farinha de rosca **2 kg**. Margarina não aparece.
- Marque "sem perda": **5 lotes**; faltam **2 kg** de farinha, **6 kg** de frango, **1 kg** de rosca.

## 4. Lista de compras (2 min)
Clique **Gerar lista de compras** (com "sem perda" desmarcado):
- 1 × Saco 5 kg (farinha), 9 × Pacote 1 kg (frango), 1 × Caixa 1 L (leite), 2 × Pacote 1 kg (rosca).
- **Total estimado R$ 331,50**. Com "sem perda": 1 saco, 6 pacotes de frango, 1 de rosca, **R$ 222,00**.
- O texto abaixo é o que vai para o WhatsApp; o botão verde abre o WhatsApp com ele.

## 5. Vários produtos (1 min)
No Simulador, marque "sem perda", digite **300** em Coxinha e **200** em Risole:
- **Proporcional**: fator **0,8** → Coxinha 2 lotes (200 un) e Risole 1 lote (100 un). É o exemplo do documento.
- **Proporcional aproveitando as sobras**: Coxinha 3 e Risole 1. **Por prioridade** (coxinha primeiro): 3 e 1.
- Digite **1** na ordem do Risole e **2** na da Coxinha: por prioridade vira Risole 2 e Coxinha 2.

## 6. Custo e preço (1 min)
**Receitas → Coxinha de frango**:
- Custo do lote **R$ 122,80**, por unidade **R$ 1,29** (já com a perda de 5%).
- Preço sugerido **R$ 2,15** (margem de 40% sobre o preço).
- **Editar**: margem 50 e preço atual 3,00 → sugerido **R$ 2,59**, lucro de **R$ 1,71** por unidade, **56,9%** de margem.

## 7. Estoque e isolamento (1 min)
- **Estoque → Contar**: farinha de trigo 12 kg, frango desfiado 12 kg. Volte ao Simulador: Coxinha passa para **380**. (Simular nunca altera o estoque; só a contagem altera.)
- Janela anônima, crie **outra** conta: o Simulador deve dizer que não há receitas.

## O que não dá para testar pelo navegador ainda
O perfil funcionário (não há tela de convite). Ele é coberto por testes automáticos: não vê custos, valores nem preço sugerido.
