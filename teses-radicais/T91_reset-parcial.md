# Tese 91 — Reset parcial (λ): suavizar o rebalanceamento troca o −1x por beta defasado

Data: 2026-12-13. Números de
`simulation/sim_t91_reset_parcial.py` (self-checks OK),
cenário 104 cruza os mesmos números. Nada aplicado ao
contrato. Sem deploy, sem dinheiro real.

## A pergunta

Todas as teses anteriores aceitaram que, no reset, o vault
ajusta o delta inteiro de volta ao alvo −1x: a T90 variou a
frequência, a T26 trocou o calendário por banda de preço, a
T36 reancora assimetricamente — mas quem ajusta, ajusta tudo.
Ninguém mediu o ajuste parcial: a cada reset, mover só uma
fração λ do gap de delta até o alvo (λ=1 é o desenho base;
λ=0 nunca rebalanceia, NAV linear no preço, morre no 2x
acumulado). Suavizar parece desconto óbvio — menos trade,
menos decay. É troca de payoff, não desconto.

## Os números

- **Lateral: o decay é o reset.** Ida e volta (+10%, −9,09%)
  por 30 dias, BTC termina onde começou: λ=1 termina em
  US$ 68.345,29 (−24,06%), λ=0,5 em US$ 81.807,09 (−9,10%),
  λ=0,25 em US$ 86.157,99 (−4,27%), λ=0 parado em
  US$ 90.000,00. Cortar λ corta o decay quase na proporção —
  porque o decay nasce de rearmar o −1x a cada volta.
- **Tendência: λ pequeno entrega a composição nos dois
  sentidos, e o beta deixa de ser −1x.** Queda de −2%/dia
  por 30 dias: λ=1 US$ 163.022,54, λ=0,5 US$ 159.722,92,
  λ=0 US$ 130.906,41. Alta de +2%/dia: λ=1 US$ 49.093,59,
  λ=0,5 US$ 47.891,89, λ=0 US$ 16.977,46. O beta após o
  reset parcial (λ=0,5) é 1,1111 depois de um dia de +10% e
  0,9091 depois de −10%; depois de +50%, 2,0000; depois de
  −50%, 0,6667. Ou seja: sub-exposto depois da queda (perde
  a continuação do crash), sobre-exposto depois da alta
  (perde mais na continuação da alta). O produto vira uma
  aposta em reversão à média embutida no hedge — o rótulo
  −1x só vale em λ=1.
- **A fronteira troca de lado conforme o caminho.** Crash de
  −50% seguido de recuperação de +100%: λ=1 zera (o reset no
  fundo rearma o −1x que a recuperação mata), λ=0,5 termina
  em US$ 45.000,00, λ=0 volta a US$ 90.000,00. Já na alta
  suave de +10%/dia o parcial morre antes: λ=0 zera no dia
  8, λ=0,25 no dia 12, λ=0,5 sobrevive 30 dias com
  US$ 1.216,11 contra US$ 3.815,20 do λ=1. E gap único de
  +100% zera qualquer λ antes do reset: o parcial não mexe
  na fronteira intraperíodo.
- **Custo: o giro não cai com λ na tendência.** O gap não
  fechado acumula e o trade seguinte é maior. Na queda de
  −2%/dia, λ=0,5 gira 91,43% do giro do λ=1; na alta de
  +2%/dia gira 100,39% — mais que o reset cheio. Só no
  lateral o giro cai de verdade (λ=0,5: 36,79% do cheio).
  Quem vender λ como economia de execução está vendendo o
  caminho lateral como se fosse todos.

## Leitura

λ é um parâmetro de produto disfarçado de parâmetro de
execução: λ<1 compra menos decay lateral e sobrevivência
ao V (crash-recuperação) e paga com beta defasado,
composição de tendência nos dois sentidos e morte mais
cedo na alta suave. Para o projeto: (1) se λ<1 entrar em
qualquer variante, o material tem que declarar o beta
defasado (1,1111/0,9091 após ±10% em λ=0,5) e a aposta em
reversão — não é mais o −1x do rótulo; (2) economia de
giro só pode ser alegada no lateral, com os 91,43%/100,39%
da tendência ao lado; (3) nada disto decide a Fase 2;
prepara a decisão junto da T26, T36, T90 e do pacote §10,
e a escolha de λ, se houver, pede série real (M9) — o λ
ótimo depende da razão reversão/tendência do caminho.

## Ressalvas

Caminhos à mão sem série real (M9): ida e volta perfeita,
tendência perfeitamente suave e V de dois dias isolam cada
efeito; o mercado real mistura reversão e tendência, e é
essa mistura que decide λ. Grade λ ∈ {0; 0,25; 0,5; 1} sem
varredura fina nem λ dependente de estado (ex.: λ maior
perto da fronteira, família T7/T26, não medido). Custo em
grade maker de 1,5 bps/lado (nenhuma venue cotada nesta
rodada, M4), giro × taxa sem compor no NAV, sem spread,
impacto, funding nem custos internos do vault. NAV bruto
salvo a linha de giro/custo; piso zero do NAV do desenho
base; liquidação do short (fronteira C1) não modelada além
do zero do NAV bruto. Modelo de delta exato para o vault
base (colateral long + short), sem margem de manutenção.
