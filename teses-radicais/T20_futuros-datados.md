# Tese 20 — Futuros datados: o carry travado na base, sem funding

**Data:** 2026-12-11. **Estado:** tese radical nova, simulada
(`simulation/sim_t20_futuros.py`, stdlib only, self-checks passam),
integrada ao material de decisão e à simulação principal (cenário 33)
na mesma rodada. Quantifica a **Tese 13** do
`RELATORIO_VIABILIDADE.md`, que existia desde 2026-12-09 sem nenhum
número. **Não é decisão tomada** — é material para o responsável pelo projeto decidir,
contra o pacote §10.

## A premissa questionada

O pacote §10 (e todas as teses de perp) assume que o carry do short é
**funding flutuante**: positivo em média (+5,6%/ano sobre o nocional
em 2026, M2), mas com 20,1% das horas negativas e correlacionado com
o caminho (M8). Um futuro com vencimento não tem funding. O carry é a
**base** — a diferença futuro/spot travada na abertura: em contango
(base positiva) o short vende acima do spot e a convergência no
vencimento paga a ele; em backwardation (base negativa) ele paga.

A honestidade central: **não há carry grátis aqui.** Arbitragem amarra
base ≈ funding esperado + juros. A T20 troca carry flutuante por
carry fixo por trimestre — e o preço da troca é a venue: futuro datado
líquido on-chain quase não existe (Tese 13), então na prática é venue
centralizada ou desenho híbrido, com custódia, KYC e margem de
variação que o desenho on-chain não tem.

## As três trilhas (colateral USDC, short 1x, passos semanais, 52 semanas)

- **PERP** — pacote semanal: payoff bruto semanal `NAV·(2 − P/P0)`,
  maker 0,03% do NAV por liquidação semanal, funding constante
  +5,6%/ano sobre o nocional 1x (baseline 2026; a versão
  correlacionada é o cenário 31/M8).
- **FUT-ADJ** — futuro trimestral com ajuste semanal de delta:
  posição `q = NAV/P` BTC, preço do futuro
  `F = P·(1 + base_anual·semanas_ate_vencimento/52)` (base decaindo
  linearmente até zero no vencimento), PnL semanal `q·(F_inicio −
  F_fim)`, taxa maker 0,015% **só sobre o delta negociado**, rolagem
  trimestral (fecha+abre) 0,03% do NAV.
- **FUT-HOLD** — o mesmo futuro segurado o trimestre inteiro sem
  ajuste: a alavancagem deriva como na T17 (fronteira de margem
  ~+100% no trimestre).

Base da tabela de caminhos: **+5,6%/ano**, igual ao funding baseline —
a comparação neutra. Nenhum número aqui é cotação de base de mercado.

## Números medidos (NAV0 = US$ 90.000, base +5,6%/ano)

| Caminho (52 semanas) | Perp | Fut-adj | Fut-hold |
|---|---|---|---|
| Plano | US$ 93.708,98 | **US$ 95.094,49** | US$ 95.061,22 |
| Lateral +5%/−4,76% semanal | US$ 82.788,53 | US$ 83.847,63 | **US$ 94.176,61** |
| Crash −10%/semana ×13, depois plano | US$ 323.097,62 | **US$ 330.267,45** | US$ 164.980,29 |
| Rally +5%/semana ×13, depois plano | US$ 48.140,19 | **US$ 48.626,84** | US$ 12.032,73 |
| Emboscada +50% semana 1, depois plano | US$ 46.904,91 | US$ 46.970,28 | **US$ 48.186,85** |
| Queda −50% semana 1, depois plano | US$ 140.513,05 | **US$ 143.190,05** | US$ 141.935,60 |
| +100% semana 1 | US$ 0 | US$ 0 | US$ 0 |
| Rally +2%/semana ×52 | US$ 32.812,03 | **US$ 33.059,85** | US$ 24.217,56 |

Sensibilidade no caminho plano (funding da perp fixo em +5,6%/ano):

| Base/ano | Perp | Fut-adj | Fut-hold |
|---|---|---|---|
| −10% | US$ 93.708,98 | US$ 81.353,04 | US$ 81.258,73 |
| −5% | US$ 93.708,98 | US$ 85.530,92 | US$ 85.506,67 |
| 0% | US$ 93.708,98 | US$ 89.919,02 | US$ 89.919,02 |
| +5,6% | US$ 93.708,98 | US$ 95.094,49 | US$ 95.061,22 |
| +10% | US$ 93.708,98 | US$ 99.364,86 | US$ 99.253,78 |
| +20% | US$ 93.708,98 | US$ 109.781,94 | US$ 109.297,14 |

**Base de equilíbrio (plano, fut-adj = perp): +4,13%/ano**, contra
funding baseline de +5,6%/ano. A diferença de ~1,47 ponto/ano é a taxa
de liquidação semanal cheia (0,03% × 52) que o ajuste de delta evita,
menos as rolagens.

## As três leituras — e a ressalva que come a vantagem

1. **A vantagem de taxa não é do futuro, é do ajuste de delta.** Nada
   impede a perp de ajustar só o delta em vez de liquidar cheia toda
   semana — o modelo do pacote cobra liquidação cheia, e é contra
   esse modelo que o fut-adj vence no plano. Se a perp ajustar delta
   (espírito da Tese 1, liquidação preguiçosa), a vantagem de
   ~1,47 ponto/ano some e sobra só a troca de carry. A pergunta real
   que a T20 levanta é sobre o **modelo de custo do pacote**, não
   sobre futuros.
2. **O que o futuro compra de verdade é previsibilidade de carry por
   trimestre** — sem horas de funding negativo, sem correlação M8 —
   pago com risco de base na rolagem: base de −10%/ano no plano custa
   ~US$ 8.647 no ano (US$ 81.353,04 vs US$ 90.000), e a base de
   equilíbrio exige +4,13%/ano sustentados a cada rolagem. Se a base
   realizada ficar abaixo disso, a perp ganha mesmo com liquidação
   cheia.
3. **Fut-hold é a T17 com trimestre**: vence disparado no lateral
   (US$ 94.176,61 vs US$ 83.847,63 — sem reancoragem semanal, sem
   decaimento) e perde feio em tendência (crash US$ 164.980,29 vs
   US$ 330.267,45; rally US$ 12.032,73 vs US$ 48.626,84). Não é
   substituto do −1x semanal; é outro produto, como a T17. A
   fronteira terminal não muda: +100% na semana zera as três trilhas;
   com base positiva a queda de −50% paga até um pouco mais que o
   bruto (a base em dólar cai pela metade junto com o preço e o short
   fica com a compressão — exposição efetiva levemente acima de 1x).

## O que quebra / não verificado

- **Venue**: futuro datado líquido é centralizado (custódia, KYC,
  margem de variação diária em dinheiro, risco de contraparte da
  venue) ou ilíquido on-chain. Isso reintroduz exatamente as
  superfícies que o desenho on-chain evita — e pior que a ponte do M7,
  porque a margem sai do vault para uma conta custodial.
- **Base real não medida**: nenhum número aqui é cotação; a base
  trimestral realizada e sua distribuição na rolagem são trabalho de
  dados (junto do M9), não de simulação. Base decaindo linear e sem
  saltos é hipótese — em estresse a base salta.
- **Contrato inverso fora**: futuro com margem em BTC tem payoff
  não-linear em dólar e não foi simulado; o modelo é linear
  (margem em USDC).
- Fechamentos semanais: liquidação intradia invisível (frequência é
  piso). Caminhos à mão, sem história real (M9). Mint/resgate em lote
  continua necessário — fluxo de usuário ajusta a posição do mesmo
  jeito (m6).

## Recomendação registrada (sem decidir)

Não adotar futuro datado como caminho principal: a vantagem medida é
artefato do modelo de liquidação cheia do pacote, e o preço é venue
centralizada. O valor da T20 é duplo e indireto: (a) força a pergunta
"por que o pacote liquida cheio toda semana em vez de ajustar delta?"
— que vale ~1,47 ponto/ano se a resposta for "não precisa"; (b) deixa
a base de equilíbrio (+4,13%/ano) como régua: se um dia houver futuro
datado on-chain líquido com base acima disso, a conta fecha. Decidir
junto com o pacote §10 e com a Tese 1.

## Perguntas para o responsável pelo projeto

1. O pacote §10 deve **ajustar delta** em vez de liquidar cheio toda
   semana (economia potencial ~1,47 ponto/ano no modelo)? Isso muda o
   número de capa −1,55%/ano — re-derivar antes de decidir o pacote?
2. Carry travado por trimestre vale venue centralizada com custódia?
   (Recomendação registrada: não como caminho principal.)
3. Se houver estudo de base: medir base trimestral realizada junto da
   série do M9, para comparar com a régua de +4,13%/ano?
4. Fut-hold trimestral como série separada (produto tipo T17), ou
   arquivar junto com a decisão da T17?
