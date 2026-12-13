# Tese 75 — DOWN como colateral de CDP: mintar dólar contra DOWN

Data: 2026-12-13. Números de
`simulation/sim_t75_down_cdp.py` (self-checks OK),
cenário 88 cruza os mesmos números. Nada aplicado ao contrato.
Sem deploy, sem dinheiro real.

## A pergunta

A T68 mediu o loop recursivo (tomar BTC contra DOWN e mintar
mais DOWN) e a T74, a reserva do tomador contra BTC. Ninguém
mediu o CDP simples que um protocolo de empréstimo criaria ao
listar o DOWN como colateral: **depositar DOWN e mintar/tomar
dólar contra ele** — o "dólar alavancado na queda". Ele é o
espelho do CDP de BTC, ou o caminho quebra o espelho?

Setup (grades ilustrativas sem fonte — medir é M4): colateral
de US$ 90.000 em DOWN, dívida D = US$ 45.000 (LTV 50%), limiar
de liquidação LT = 75% (liquida quando o colateral vale
US$ 60.000). Comparação: o mesmo CDP com 1 BTC a US$ 90.000.

## Os números

- **Num dia, o espelho é exato.** O CDP de DOWN liquida com o
  BTC a US$ 120.000 (+33,33%); o de BTC, a US$ 60.000
  (−33,33%). Com dívida de US$ 58.500 (LTV 65%) bastam +13,33%
  num dia (US$ 102.000); com US$ 63.000 (70%), +6,67%
  (US$ 96.000). Quem lê só a fronteira de um dia conclui que
  listar DOWN é simétrico a listar BTC. Não é.
- **Na tendência, o colateral compõe — a favor e contra.**
  Rally de +10%/dia liquida o CDP de DOWN em 3,85 dias, quando
  o BTC acumulou +44,31% (o colateral cai 0,9^n); rally lento
  de +2%/dia liquida em 20,07 dias com BTC +48,80% acumulado —
  a fronteira efetiva se aproxima da fronteira do vault
  (+50%), não dos +33% do dia único. No sentido bom: crash de
  −10%/dia × 10 leva o colateral a US$ 233.436,82 e o LTV a
  19,28% — o CDP de BTC, no mesmo caminho, liquida em 3,85
  dias (−33,33% acumulado). O CDP de DOWN é uma aposta com
  folga crescente quando acerta e relógio quando erra.
- **No lateral volátil, liquida sem o BTC sair do lugar.** É a
  quebra principal do espelho: o CDP de BTC num lateral que
  termina igual não muda; o de DOWN derrete pelo decay (T72).
  Lateral de ±10% liquida em 44,19 dias (em 30 dias o
  colateral já é US$ 68.345,29, LTV 65,84%); ±5% em 169,89
  dias (30 dias: US$ 83.781,36, LTV 53,71%); ±2% em 1.033,53
  dias (30 dias: US$ 88.946,97, LTV 50,59%). O colateral DOWN
  tem **data de validade** que o colateral BTC não tem.
- **Juros antecipam o relógio.** A 8%/ano (grade), com BTC
  parado e sem decay, a dívida sozinha liquida em 5,27 anos
  (D chega a US$ 67.500). Juros + lateral de ±2% juntos:
  liquidação em 673 dias, colateral de US$ 69.115,88. Dívida
  que cresce contra colateral que derrete é um cerco dos dois
  lados — o CDP de BTC só sofre um deles.
- **A cascata tem sinal trocado.** Liquidar CDP de BTC vende
  BTC e empurra o preço para baixo, liquidando o próximo.
  Liquidar CDP de DOWN vende/resgata DOWN — e o resgate fecha
  short comprando BTC (T66): liquidar US$ 1 mi de DOWN gera
  ~US$ 2 mi de compra de BTC; US$ 10 mi geram ~US$ 20 mi
  (impacto na grade ilustrativa de 1% por US$ 10 mi de fluxo:
  +0,20% e +2,00% no BTC). A realimentação positiva existe na
  **alta**, exatamente quando o vault também está perto da
  própria fronteira — os dois estresses coincidem.
- **Haircut honesto é função do horizonte.** Para sobreviver
  a 90 dias de lateral sem top-up, a dívida máxima é
  US$ 54.452,57 a ±5% (LTV inicial de 60,50%) e só
  US$ 29.559,83 a ±10% (LTV inicial de 32,84%) — contra os
  75% que o LT sugeriria num dia. Listar DOWN com os mesmos
  parâmetros do BTC (LTV 50–65%, LT 75%) é precificar um
  colateral com decay como se fosse um colateral parado.

## Leitura

Se algum protocolo listar o DOWN, o parâmetro que importa não
é o LT de um dia — é o **orçamento de decay**: LTV inicial
máximo por horizonte e volatilidade, top-up ou amortização
programados, e divulgação de que a liquidação pode chegar com
o BTC parado. Para o projeto, há uma decisão anterior: apoiar
a listagem (com haircut por horizonte publicado) ou desencorajar
— porque a cascata de sinal trocado acopla o estresse do CDP
ao estresse do vault na alta, e o desconto de saída no estresse
(T40/T62) cai sobre quem liquida. O produto "dólar contra DOWN"
também compete com a T70 (BTC+DOWN 50/50 rebalanceado é caixa
sintético sem dívida nem liquidação): o CDP só vence para quem
quer alavancagem na queda com dólar na mão hoje, pagando juros
e o relógio do decay.

## Ressalvas

LT = 75%, juros de 8%/ano e impacto de 1% por US$ 10 mi são
grades ilustrativas sem fonte (medir é M4); protocolos reais
têm liquidação parcial, leilão, oráculo e bônus próprios.
DOWN bruto: funding (que pode compensar parte do decay,
T72), custos internos do vault, desconto T40/T62 na venda
forçada e taxas fora. Payoff diário −r do desenho base, sem a
fronteira de liquidação do short dentro do dia. Sem série
real (M9), impostos fora. Nada disto decide a Fase 2; prepara
a decisão junto da T40, T62, T66, T68, T70 e do pacote §10.
