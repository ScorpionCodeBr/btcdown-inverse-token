# Tese 99 — Janela dupla: discordância de sinal como alarme de troca

> Tese radical (2026-12-13), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t99_janela_dupla.py`
> (semente fixa 99), cenário 112 cruza os mesmos.

## A pergunta

A T98 ressalvou: troca de regime era um degrau
único no dia 45, taxas intermediárias não medidas,
e a janela 60 colapsa na troca (−2,3%/32,6% de
captura). Dá para ficar com a dose da janela 60
sem pagar o atraso? A candidata natural é a
**janela dupla**: rampa 0,10 sobre φ̂ de 60 dias,
mas se φ̂30 e φ̂60 discordam de sinal, usa a
janela 30 — discordância é o alarme de que o
regime trocou. Variante de controle: média das
duas rampas.

## O desenho medido

2.000 caminhos AR(1) de 90 dias por regime
(σ = 3,5%/dia, histórico prévio de 90 dias):
φ fixo em {−0,4; 0; +0,1}, troca de sinal no
dia 45 nos dois sentidos, e troca periódica a
cada 30 e a cada 15 dias começando em −0,4.
Regras: λ = 1, oráculo, rampa 0,10 janela 30,
rampa 0,10 janela 60, dupla e média.

## Os números

- **A dupla recupera quase toda a perda da
  janela 60 na troca única.** Troca − → +:
  captura 54,3% (US$ 85.983,04) contra 61,5% da
  janela 30 e 11,9% da janela 60. Troca + → −:
  54,3% (US$ 86.494,25) contra 56,4%/34,7%.
  A média das rampas fica no meio (32,0%/48,3%)
  — suavizar não é alarmar.
- **Troca a cada 30 dias: a dupla é a melhor
  das quatro** (44,8%, US$ 86.938,97, contra
  44,0% da janela 30 e 17,6% da 60). Troca a
  cada 15 dias mata todo mundo: captura 8,1%
  (dupla), 9,8% (janela 30), −0,6% (janela 60)
  — regime que troca mais rápido que a janela
  curta não tem estimador, tem ruído. Aí o
  λ adaptativo inteiro desliga e volta o λ = 1.
- **Com φ estável, a dupla cobra pouco.** A
  φ = −0,4 captura 98,7% (US$ 89.413,97), entre
  os 98,3% da janela 30 e os 100,0% da 60.
  A φ = +0,1 a dose volta para perto da janela
  30 (NAV mediano US$ 84.474,85 contra
  US$ 84.613,70 da 60 e US$ 84.445,50 da 30):
  discordância por ruído dispara a janela curta
  mesmo sem troca. A φ = 0, US$ 84.987,92,
  entre as duas.

## Leitura

A janela dupla transforma a aposta binária da
T98 (30 prudente × 60 ótima-se-estável) numa
regra só que fica a poucos pontos da melhor em
cada regime medido — exceto o de troca a cada
15 dias, onde nenhuma janela funciona e a
resposta honesta é λ = 1. O preço é a dose a
φ ≥ 0, que volta a ser a da janela 30. Isso não
dispensa o M9: se a taxa real de troca for de
15 dias ou menos, a família inteira cai; se for
de 30+, a dupla é a forma de referência. Nada
disto decide a Fase 2; prepara a decisão junto
da T26, T36, T90–T98 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ e períodos de
troca (15/30/45 dias) são grade, não estimativa;
troca periódica determinística não é processo de
troca aleatório; histórico prévio de 90 dias é
generoso com a janela 60 e com a dupla; medianas
de 2.000 caminhos têm erro de amostragem e
diferenças abaixo de ~0,5% não são ranking (dupla
× janela 30 na troca de 30 dias empata); NAV
bruto de funding/custos, piso zero, liquidação
C1 não modelada além do zero do NAV bruto; giro
no CSV, sem custo de troca de λ precificado além
do giro do próprio reset.
