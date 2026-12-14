# Tese 101 — Durações assimétricas: quem é longo manda

> Tese radical (2026-12-13), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t101_duracoes_assimetricas.py`
> (semente fixa 101), cenário 114 cruza os mesmos.

## A pergunta

A T100 mediu Markov simétrico — mesma duração média
nos dois regimes, metade dos dias em cada — e
ressalvou que regimes reais podem ser assimétricos.
E se o regime de reversão (φ = −0,4) durar em média
D− dias e o de momentum (φ = +0,4) D+ dias, com
D− ≠ D+? A fração estacionária de dias em reversão
passa a ser D−/(D−+D+). A captura da rampa 30
depende da duração média, ou de qual regime é o
longo?

## O desenho medido

2.000 caminhos AR(1) de 90 dias por par
(D−, D+) ∈ {(15,15); (15,60); (60,15); (30,90);
(90,30)} dias (σ = 3,5%/dia, histórico prévio de
90 dias do mesmo processo, estado inicial na
distribuição estacionária). Regras: λ = 1, oráculo,
rampa 0,10 janela 30 e janela dupla da T99. Fração
mediana de dias φ<0: 51,1% (15×15), 14,4% (15×60),
85,6% (60×15), 16,7% (30×90), 84,4% (90×30) —
confere com a estacionária de cada par.

## Os números

- **Quem é longo manda, não a média.** Com a mesma
  soma de durações, inverter o par inverte o
  resultado: rampa 30 captura 3,8% do ganho do
  oráculo em (15,60) contra 85,4% em (60,15); e
  37,0% em (30,90) contra 87,6% em (90,30). O par
  simétrico (15,15) fica no meio, 31,1% — perto dos
  32,9% da T100, como devia.
- **O prêmio também é assimétrico.** O ganho mediano
  do oráculo sobre o λ = 1 é US$ 868,37 em (15,60)
  e US$ 1.493,35 em (30,90), contra US$ 4.028,74 em
  (60,15) e US$ 3.939,32 em (90,30). Reversão curta
  e rara quase não tem o que capturar; reversão
  longa é onde o λ parcial paga. Em (15,60) a rampa
  vence o λ = 1 em só 25,6% dos caminhos, apesar da
  mediana US$ 33,33 acima — mediana sem taxa de
  vitória engana quando o prêmio é pequeno.
- **A janela dupla ressuscita sob assimetria.** Ela
  vence a rampa 30 nos dois pares de soma 75
  (19,0% × 3,8% em (15,60); 91,3% × 85,4% em
  (60,15)) e empata nos de soma 120 (36,8% × 37,0%;
  84,6% × 87,6%). O arquivamento da dupla na T100
  valia para o mundo simétrico; com regimes de
  durações distintas, o alarme de discordância volta
  a pagar — mas só onde a captura já é extrema ou
  quase nula.

## Leitura

O M9 não mede "a duração média do regime": mede o
par (D−, D+) — ou, o que dá no mesmo, a fração de
dias em reversão e a duração típica de cada lado.
Se a reversão for o regime curto e raro, λ
adaptativo quase não tem prêmio e o λ = 1 volta a
ser a resposta por falta de objeto; se for o longo,
a captura passa de 85% e até a janela dupla volta
à mesa. Nada disto decide a Fase 2; prepara a
decisão junto da T26, T36, T90–T100 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/pares são grade, não
estimativa; durações geométricas sem duração mínima
nem φ contínuo; captura é razão de medianas e fica
instável quando o ganho do oráculo é pequeno
((15,60): denominador de US$ 868,37 — ler junto da
taxa de vitória de 25,6%); histórico prévio de 90
dias do mesmo processo; medianas de 2.000 caminhos
têm erro de amostragem e diferenças abaixo de
~0,5% não são ranking; NAV bruto de funding/custos,
piso zero, liquidação C1 não modelada além do zero
do NAV bruto; giro no CSV, sem custo de troca de λ
precificado além do giro do próprio reset.
