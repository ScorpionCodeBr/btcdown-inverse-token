# Tese 102 — Forma da duração: regime regular cega o estimador

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t102_forma_duracao.py`
> (semente fixa 102), cenário 115 cruza os mesmos.

## A pergunta

A T101 ressalvou durações geométricas sem duração
mínima. Com a mesma duração média de 30 dias nos
dois regimes (φ = −0,4/+0,4, metade dos dias em
cada), a forma da distribuição importa? Cinco
formas: GEOM (geométrica p = 1/30, CV ≈ 0,98),
MIN15 (mínimo 15 + geométrica de média 15,
CV ≈ 0,52), MIN25 (mínimo 25 + geométrica de
média 5, CV ≈ 0,18), FIXO (30 exatos, CV = 0) e
MISTURA (5 ou 55 dias com probabilidade 1/2,
CV ≈ 0,83). A intuição diz que regime regular
deveria ajudar o estimador; é verdade?

## O desenho medido

2.000 caminhos AR(1) de 90 dias por forma
(σ = 3,5%/dia, histórico prévio de 90 dias do
mesmo processo, fase inicial aleatorizada com
descarte uniforme de 0–60 dias). Regras: λ = 1,
oráculo, rampa 0,10 janela 30 e janela dupla da
T99. Trocas medianas 3 em 90 dias e fração
mediana de dias φ<0 entre 49,4% e 50,0% em todas
as formas — a média é a mesma, só a forma muda.

## Os números

- **Regularidade destrói a captura.** A rampa 30
  captura 45,6% do ganho do oráculo na GEOM e
  50,6% na MISTURA, mas só 5,1% na MIN15, −3,2%
  na MIN25 e −17,5% na FIXO — mediana abaixo do
  λ = 1, vencendo-o em só 41,2% dos caminhos.
  A janela dupla não resgata (FIXO −19,9%).
- **O prêmio não é o problema.** O ganho mediano
  do oráculo sobre o λ = 1 fica entre
  US$ 2.251,20 (GEOM) e US$ 2.521,36 (MIN25) em
  todas as formas. O que some é a capacidade de
  enxergar o regime, não o valor de enxergá-lo.
- **Manda a fração de dias em regimes mais longos
  que a janela.** Dias em regimes com duração
  > 30 dias: MISTURA 91,7% (os regimes de 55 dias
  contêm 55/60 dos dias), GEOM 72,3%, MIN15
  54,6%, MIN25 40,2%, FIXO 0% — a mesma ordem da
  captura, sem exceção. Com duração fixa igual à
  janela, toda janela de 30 dias mistura os dois
  regimes e φ̂ fica diluído perto de zero; a
  cauda longa da geométrica é o que dá janelas
  "puras" ao estimador (amostragem enviesada pelo
  comprimento: dia sorteado mora em regime longo).

## Leitura

O M9 não mede só o par de durações médias
(D−, D+) da T101: mede a distribuição — em
particular a fração de dias em regimes mais
longos que a janela do estimador. Regime
"bem-comportado" com duração típica perto da
janela é o pior mundo para λ adaptativo com essa
janela, e a geométrica das T100–T101 era, sem
querer, generosa com o estimador. Nada disto
decide a Fase 2; prepara a decisão junto da T26,
T36, T90–T101 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas são grade,
não estimativa; a janela (30) igual à duração
média (30) maximiza a ressonância da forma FIXO —
janela menor sob duração regular não foi medida
e é a próxima pergunta natural; φ simétrico
±0,4 e durações simétricas entre regimes (a
assimetria da T101 combinada com forma fica
aberta); captura é razão de medianas; medianas
de 2.000 caminhos têm erro de amostragem e
diferenças abaixo de ~0,5% não são ranking; NAV
bruto de funding/custos, piso zero, liquidação
C1 não modelada além do zero do NAV bruto; giro
no CSV, sem custo de troca de λ precificado além
do giro do próprio reset.
