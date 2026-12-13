# Tese 69 — DOWN como hedge de receita futura em BTC

Data: 2026-12-13. Números de `simulation/sim_t69_hedge_receita.py`
(self-checks OK), cenário 82 cruza os mesmos números. Nada aplicado
ao contrato. Sem deploy, sem dinheiro real.

## A pergunta

A T39 tratou o hedge do **estoque** (BTC já detido). Quem vai
**receber** BTC no futuro — minerador, prestador pago em BTC — e tem
custos em USD quer travar hoje o valor em USD da receita. Comprar
DOWN no valor nocional da receita (1 BTC a US$ 90.000 → US$ 90.000
em DOWN) trava esse valor?

## Os números

- **Um dia: hedge perfeito.** BTC −50%: receita US$ 45.000 + DOWN
  US$ 135.000 − capital US$ 90.000 = **US$ 90.000** exatos. BTC
  +50%: US$ 135.000 + US$ 45.000 − US$ 90.000 = **US$ 90.000**.
  Taxas de montar/desmontar a 10 bps/lado: US$ 180 (0,20%).
- **Tendência multi-dia: o hedge estático é long gamma.** +10%/dia
  ×7: patrimônio US$ 128.431,26 (sem hedge US$ 175.384,54).
  −10%/dia ×10 e +10%/dia ×10 dão o mesmo US$ 174.817,88 — ganha
  nas tendências dos dois lados, acima do alvo de US$ 90.000.
- **Lateral volátil: o gamma se paga em decay.** ±10% por 10 dias
  (BTC de volta a US$ 90.000): patrimônio US$ 82.110,34, sangria de
  **US$ 7.889,66** (8,77% do nocional). Em 30 dias: US$ 68.345,29,
  sangria de US$ 21.654,71 (24,06%).
- **Capital: 100% do nocional.** O hedge via DOWN exige US$ 90.000
  parados; um perp curto a 20% de margem (grade) exige US$ 18.000.
  O capital extra de US$ 72.000 a 5%/ano (grade) custa US$ 3.600/ano
  = 4,00% do nocional — antes de funding e decay. Hedge com metade
  do capital é delta −0,5: BTC −50% deixa US$ 67.500, não US$ 90.000.
- **Fronteira:** BTC +100% num dia zera o DOWN e a receita dobra —
  patrimônio US$ 90.000 exatos, sem folga nenhuma para taxas.
- **Risco de quantidade:** se a receita real for 0,5 BTC (hashrate,
  dificuldade, cliente que atrasa) com hedge cheio, BTC −50% deixa
  US$ 67.500 e BTC +50% deixa **US$ 22.500** — o hedge vira aposta
  especulativa descoberta justamente na alta.

## Leitura

O DOWN trava a receita de **um dia** perfeitamente, mas como hedge
de fluxo ele é um instrumento long gamma financiado com 100% de
capital: ganha em tendência, sangra no lateral e amplifica erro de
quantidade da receita. Contra um perp curto, perde em eficiência de
capital (4,00%/ano só de oportunidade na grade) e ganha em não ter
liquidação de margem nem venue — troca custo de capital por
ausência de chamada de margem. Não é seguro de receita; é uma
posição convexa que precisa ser dimensionada pela receita mínima
garantida, não pela esperada.

## Ressalvas

Margem de perp (20%) e custo de oportunidade (5%/ano) são grades
ilustrativas sem fonte — medir é M4. Funding do perp e do vault
fora; desconto secundário do DOWN (T40) fora; receita tratada como
1 BTC certo salvo no caso E; sem série real (M9); impostos e
contabilidade do hedge fora do modelo.

## Decisões para o responsável pelo projeto

1. Documentar o uso hedge-de-receita no whitepaper com a tabela
   (perfeito em 1 dia, sangria de 8,77% em 10 dias laterais,
   capital de 100%), ou não mirar esse público?
2. Guia de dimensionamento pela receita mínima garantida entra na
   documentação, dado o caso de 0,5 BTC (US$ 22.500 na alta)?
3. Comparação honesta com perp curto (capital × margem/liquidação)
   publicada, ou só o produto?

Decidir junto com a T39, a T40 e o pacote §10.
