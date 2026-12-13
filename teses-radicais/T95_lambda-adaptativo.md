# Tese 95 — λ adaptativo: o sinal dá para estimar, a troca de regime cobra o atraso

> Tese radical (2026-12-13), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t95_lambda_adaptativo.py`
> (semente fixa 95), cenário 108 cruza os mesmos.

## A pergunta

A T94 fechou com uma condição: λ parcial só paga com
φ negativo **medido** (M9), e o canto ótimo troca com
o sinal de φ. Faltou medir a medição: dá para estimar
o sinal de φ em tempo real, rápido o bastante para a
regra adaptativa capturar o ganho do oráculo — ou o
erro/atraso do estimador come o prêmio?

## O desenho medido

Regra adaptativa: a cada reset, estima a
autocorrelação lag-1 dos últimos W dias (W ∈ {30, 60,
90}); φ̂ < 0 → λ = 0,25, senão λ = 1. Variante com
limiar: λ = 0,25 só se φ̂ < −0,15 (janela 60).
Comparações: λ = 1, λ = 0,25 fixo, catraca da T92 e
**oráculo** (conhece o φ verdadeiro do dia — o teto
do que estimar perfeito valeria). 2.000 caminhos
AR(1) de 90 dias por regime (σ = 3,5%/dia, 90 dias de
histórico pré-caminho só para o estimador): φ fixo em
{−0,4; 0; +0,4} e troca de sinal no dia 45 nos dois
sentidos (−0,4 → +0,4 e +0,4 → −0,4).

## Os números

- **φ fixo: estimar é fácil.** A φ = −0,4 o adaptativo
  de janela 60 empata com o oráculo ao centavo na
  mediana (US$ 89.225,80, +5,55% sobre o λ = 1 de
  US$ 84.530,43; janela 30 captura 99,6% do ganho do
  oráculo). A φ = +0,4 a janela 60 também empata com
  o λ = 1/oráculo (US$ 83.891,02; janela 30 fica
  −0,05%). Com |φ| = 0,4 o sinal aparece em qualquer
  janela razoável — o erro-padrão de φ̂ é ~1/√W, bem
  menor que 0,4.
- **φ = 0: o estimador é viesado para ligar.** Sem
  autocorrelação nenhuma, a regra de sinal fica em
  λ = 0,25 em 58,89% dos dias (mediana por caminho) —
  a autocorrelação amostral tem viés negativo de
  ~−1/(W−1), então "φ̂ < 0" dispara mais da metade
  do tempo no ruído puro. O custo mediano é ~zero
  (US$ 84.761,30–84.780,06 contra US$ 84.554,09 do
  λ = 1, dentro do ruído de amostragem), mas o
  rótulo mente: metade do tempo o produto estaria em
  modo aposta sem aposta nenhuma existir. O limiar
  −0,15 corrige o falso positivo (liga em 3,33% dos
  dias, mediana US$ 84.443,26, −0,13%).
- **Troca de regime: o atraso é assimétrico e a
  janela longa morre.** De −0,4 para +0,4 no dia 45,
  o oráculo ganha +2,53% sobre o λ = 1
  (US$ 86.369,17 contra US$ 84.239,58); a janela 30
  captura 65,4% desse ganho (US$ 85.632,50, vence o
  λ = 1 em 72,85% dos caminhos), a janela 60 captura
  ~0% (US$ 84.232,36) e a janela 90 fica abaixo do
  λ = 1 (US$ 83.999,36, −0,29%): quando o regime vira
  momentum, ficar em λ baixo esperando a janela
  virar é exatamente o erro caro da T94. No sentido
  contrário (+0,4 → −0,4) o atraso só custa ganho
  perdido: janela 30 captura 70,6% (US$ 86.192,32,
  vence em 93,05%), janela 60 captura 56,0% e janela
  90, 24,3% do ganho do oráculo de +2,69%.
- **Limiar troca falso positivo por atraso.** A
  variante φ̂ < −0,15 (janela 60) quase zera o falso
  positivo a φ = 0, mas na troca −0,4 → +0,4 captura
  40,6% (melhor que os ~0% da janela 60 sem limiar,
  porque desliga mais cedo) e na troca contrária só
  26,5% (liga tarde demais). Não há limiar grátis:
  ele desloca o erro entre os dois sentidos da troca.
- **A catraca não substitui estimar.** Nas trocas ela
  fica colada no λ = 1 (−0,07% e +0,39%): sem ler φ,
  ela não sabe em que metade do caminho está.

## Leitura

A condição da T94 é operacionalizável **se** |φ| for
grande e estável: com φ = ±0,4 fixo, janela 30–60
reproduz o oráculo. O problema real não é estimar, é
**a troca**: o ganho adaptativo mora em reagir em
~30 dias, e janela de 60–90 dias — a que um comitê
aprovaria por "robustez estatística" — entrega o
ganho inteiro de volta na troca para momentum, que
é justamente o sentido em que λ baixo sangra. E a
φ ≈ 0, o caso mais provável se o M9 não achar
autocorrelação forte, a regra de sinal pura passa
mais da metade do tempo em modo aposta por viés do
estimador: limiar negativo (ou viés corrigido) é
obrigatório, não refinamento. Ou seja: λ adaptativo
não dispensa o M9 — ele o transforma em três
medições (nível de φ, estabilidade/taxa de troca de
sinal, e φ perto de zero), e só entra com janela
curta, limiar declarado e o rótulo de que entre
trocas o produto pode estar no canto errado por
semanas. Nada disto decide a Fase 2; prepara a
decisão junto da T26, T36, T90–T94 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ = ±0,4 é grade larga de
estresse — se o φ real for ±0,1, o erro-padrão de
janela 30 (~0,18) engole o sinal e esta tese não
vale; troca de regime é um degrau único no dia 45,
sem deriva gradual, cauda gorda nem agrupamento de
volatilidade; histórico pré-caminho de 90 dias no φ
inicial é generoso com o estimador (lançamento real
começaria sem histórico ou com histórico de outro
regime); medianas de 2.000 caminhos têm erro de
amostragem e diferenças abaixo de ~0,5% não são
ranking (o "ganho" a φ = 0 é ruído); NAV bruto de
funding/custos, piso zero, liquidação C1 não
modelada além do zero do NAV bruto. O giro do
adaptativo fica entre o do λ = 0,25 e o do λ = 1
(ver CSV), sem custo de troca de λ precificado além
do giro do próprio reset.
