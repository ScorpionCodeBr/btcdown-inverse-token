# Tese 100 — Troca de regime aleatória: o relógio era o vilão

> Tese radical (2026-12-13), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t100_troca_markov.py`
> (semente fixa 100), cenário 113 cruza os mesmos.

## A pergunta

A T99 mediu trocas periódicas determinísticas
(15/30 dias) e ressalvou: troca periódica não é
processo aleatório. No mundo real a duração de
cada regime varia — regimes curtos e longos
misturados. O colapso a cada 15 dias e a vitória
da janela dupla sobrevivem quando a troca vira
uma cadeia de Markov de dois estados,
φ ∈ {−0,4; +0,4}, com probabilidade diária de
troca p = 1/D (duração média D, durações
geométricas)?

## O desenho medido

2.000 caminhos AR(1) de 90 dias por
D ∈ {15; 30; 60; 120} dias (σ = 3,5%/dia,
histórico prévio de 90 dias gerado pelo mesmo
processo, estado inicial 50/50). Regras: λ = 1,
oráculo, rampa 0,10 janela 30, rampa 0,10 janela
60 e a janela dupla da T99. Trocas medianas em
90 dias: 6 (D = 15), 3 (D = 30), 1 (D = 60/120).

## Os números

- **O colapso dos 15 dias era do relógio, não da
  taxa.** Com D = 15 aleatório, a rampa 30 captura
  32,9% do ganho do oráculo (US$ 87.486,41) e a
  dupla 26,8% (US$ 87.353,78) — contra 9,8%/8,1%
  na troca determinística a cada 15 dias da T99.
  Durações geométricas misturam regimes longos
  exploráveis com os curtos; o relógio só tinha
  regimes curtos. A fronteira "λ = 1 se trocar a
  cada ≤15 dias" da T99 não se sustenta sem saber
  a distribuição das durações.
- **A janela dupla não paga a complexidade sob
  troca aleatória.** A rampa 30 simples empata ou
  vence a dupla em toda a grade: D = 15
  (32,9% × 26,8%), D = 30 (50,9% × 51,3%, empate),
  D = 60 (64,3% × 57,1%), D = 120 (85,6% × 84,3%,
  empate). O alarme de discordância só ganhava no
  mundo determinístico, onde a troca tinha hora
  marcada para o alarme tocar.
- **A janela 60 perde em toda a grade**
  (17,3%/37,6%/40,0%/74,1% de captura): com troca
  aleatória não há regime estável garantido que
  pague o atraso dela. E a captura cresce com D
  para todo mundo — duração média é a variável
  que manda, mas a forma da distribuição decide
  quanto.

## Leitura

Sob o processo aleatório mais simples, a forma de
referência da família volta a ser a rampa 0,10
janela 30 da T97/T98 — a janela dupla da T99 era
otimização para um relógio que o mercado não tem.
E o critério de desligamento muda: não é "troca a
cada ≤15 dias" (média), é a distribuição de
durações que o M9 medir — com cauda de regimes
longos, até D = 15 mantém captura positiva.
Nada disto decide a Fase 2; prepara a decisão
junto da T26, T36, T90–T99 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/D são grade, não
estimativa; Markov simétrico de dois estados com
durações geométricas é o processo aleatório mais
simples, não o real (regimes reais podem ter
duração mínima, assimetria ou φ contínuo);
comparação com a T99 é entre processos diferentes
(estacionário 50/50 aqui, início em −0,4 lá), a
captura é comparável, o NAV absoluto não;
histórico prévio de 90 dias do mesmo processo;
medianas de 2.000 caminhos têm erro de
amostragem e diferenças abaixo de ~0,5% não são
ranking (D = 30 e D = 120 empatam); NAV bruto de
funding/custos, piso zero, liquidação C1 não
modelada além do zero do NAV bruto; giro no CSV,
sem custo de troca de λ precificado além do giro
do próprio reset.
