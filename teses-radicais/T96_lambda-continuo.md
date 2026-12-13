# Tese 96 — λ contínuo: dose honesta, captura diluída

> Tese radical (2026-12-13), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t96_lambda_continuo.py`
> (semente fixa 96), cenário 109 cruza os mesmos.

## A pergunta

A T95 mediu a regra binária (φ̂ < 0 → λ = 0,25,
senão λ = 1) e deixou duas lacunas: |φ| pequeno (a
grade era ±0,4, com a ressalva de que |φ| ≲ 0,1 o
erro do estimador engole) e o salto discreto (a
φ = 0 o binário passa 58,89% dos dias no canto 0,25
por viés do estimador). λ contínuo proporcional a
φ̂ resolve os dois — ou só dilui a captura?

## O desenho medido

λ = clip(1 + k·φ̂, 0,25, 1), φ̂ lag-1 de janela
30/60 dias: k = 1,875 (φ̂ = −0,4 → λ = 0,25;
φ̂ = −0,1 → λ = 0,8125; φ̂ ≥ 0 → λ = 1), metade da
inclinação (k = 0,9375) e variante com λ suavizado
por EWMA (α = 0,1/dia) sobre o alvo contínuo.
Comparações: λ = 1, binário janela 30 (T95) e
oráculo. 2.000 caminhos AR(1) de 90 dias por regime
(σ = 3,5%/dia, histórico prévio de 90 dias): φ fixo
em {−0,4; −0,1; 0; +0,1; +0,4} e troca de sinal no
dia 45 nos dois sentidos.

## Os números

- **φ negativo: o contínuo nunca chega ao canto.**
  A φ = −0,4 o oráculo ganha +5,66% sobre o λ = 1
  (US$ 89.972,17 contra US$ 85.154,04); o binário
  captura 99,5% (US$ 89.950,15), o contínuo janela
  30 só 86,3% (US$ 89.310,91, λ médio 0,37 — φ̂
  ruidoso raramente sustenta −0,4, então λ raramente
  toca 0,25) e o de janela 60, 91,3%. Metade da
  inclinação captura 55,7%: captura cresce com k, e
  k → ∞ é o binário. Não há inclinação grátis.
- **φ = −0,1: o binário sobrevive ao φ pequeno.**
  Contra a ressalva da T95, o oráculo ainda ganha
  +2,12% (US$ 87.332,03 contra US$ 85.518,19) e o
  binário captura 76,5% (US$ 86.904,81, λ = 0,25 em
  77,78% dos dias — o sinal aparece mesmo com
  |φ| = 0,1 em janela 30). O contínuo captura só
  33,9% (US$ 86.132,78, λ médio 0,74): o mapa
  entrega λ = 0,8125 já no φ verdadeiro, dose fraca
  demais para o prêmio que existe.
- **φ ≥ 0: o contínuo conserta a dose.** A φ = 0 o
  λ médio é 0,85 (contínuo 30) contra 0,57 do
  binário; a φ = +0,1, 0,93 contra 0,72, e a
  mediana fica +0,11% sobre o λ = 1 contra −0,21%
  do binário; a φ = +0,4 o contínuo empata com o
  λ = 1 (US$ 85.908,39–85.929,75) e o binário perde
  −0,48% (US$ 85.516,31). Diferenças de NAV aqui são
  da ordem do ruído de amostragem; o que é robusto
  é a dose: o contínuo erra em λ ≈ 0,9, o binário
  erra no canto.
- **Troca de regime: cada um ganha um sentido.** De
  −0,4 para +0,4 o contínuo captura 62,4% do ganho
  do oráculo contra 53,5% do binário — sair aos
  poucos cobra menos que esperar o sinal virar. No
  sentido contrário (+0,4 → −0,4) o binário captura
  76,0% contra 62,7%: entrar aos poucos perde o
  começo do prêmio.
- **Suavizar o λ é atraso puro.** A variante EWMA
  captura 18,3%/40,0% nas trocas, pior que o
  contínuo cru nos dois sentidos e pior até na
  troca para momentum, onde sair devagar era a
  hipótese: dominada, arquivar.

## Leitura

λ contínuo não resolve as lacunas da T95 de graça;
ele **troca captura por dose**. Onde φ é negativo
— o único lugar em que λ parcial paga (T94) — o
mapa linear entrega λ médio 0,37–0,74 em vez do
canto 0,25 e devolve 13–43 pontos percentuais da
captura, inclusive a φ = −0,1, onde o binário,
contra a ressalva anterior, ainda captura três
quartos do prêmio. Onde φ ≥ 0 o contínuo é
honesto: erra com λ ≈ 0,9 em vez de passar metade
do tempo no canto por viés do estimador, e sai
melhor na troca para momentum, o sentido caro. A
escolha binário × contínuo é, portanto, uma escolha
de qual erro o produto prefere declarar: dose cheia
com falso positivo no canto, ou dose proporcional
que nunca entrega o prêmio inteiro. E nada disto
dispensa o M9: sem medir nível e troca de φ, nem o
sinal nem a dose têm base. Nada disto decide a
Fase 2; prepara a decisão junto da T26, T36,
T90–T95 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ são grade, não
estimativa; k ∈ {0,9375; 1,875} sem varredura fina
nem mapa não-linear (ex.: λ = 0,25 só abaixo de
φ̂ = −0,15 com rampa curta — não testado); troca de
regime é degrau único no dia 45, histórico prévio
de 90 dias no φ inicial é generoso; medianas de
2.000 caminhos têm erro de amostragem e diferenças
abaixo de ~0,5% não são ranking (os sinais a
φ ≥ 0 são dose, não NAV); NAV bruto de
funding/custos, piso zero, liquidação C1 não
modelada além do zero do NAV bruto; giro do
contínuo fica entre o do binário e o do λ = 1
(ver CSV), sem custo de troca de λ precificado
além do giro do próprio reset.
