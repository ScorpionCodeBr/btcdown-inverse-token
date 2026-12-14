# Tese 97 — λ com rampa curta: captura de volta, dose no meio

> Tese radical (2026-12-13), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t97_lambda_rampa.py`
> (semente fixa 97), cenário 110 cruza os mesmos.

## A pergunta

A T96 mediu λ contínuo linear e deixou explicitamente
não testado o mapa não-linear: λ = 0,25 já abaixo de
φ̂ = −0,15, com rampa curta até 1 em φ̂ = 0. A rampa
recupera a captura que o linear diluiu sem devolver
toda a dose honesta onde φ ≥ 0 — ou só desloca o
compromisso?

## O desenho medido

Rampas de largura 0,10/0,15/0,20 (canto 0,25 em
φ̂ ≤ −largura, 1 em φ̂ ≥ 0, linear entre, janela
30) e o degrau puro no limiar −0,15, contra λ = 1,
binário janela 30 (T95), contínuo k = 1,875 (T96) e
oráculo. 2.000 caminhos AR(1) de 90 dias por regime
(σ = 3,5%/dia, histórico prévio de 90 dias): φ fixo
em {−0,4; −0,1; 0; +0,1; +0,4} e troca de sinal no
dia 45 nos dois sentidos.

## Os números

- **φ negativo: a rampa curta traz a captura de
  volta.** A φ = −0,4 o oráculo ganha US$ 90.665,70
  contra US$ 86.025,76 do λ = 1; a rampa 0,10
  captura 97,5% (US$ 90.548,04, λ médio 0,25), a
  0,15 captura 96,7% e a 0,20, 94,7% — contra
  99,1% do binário e só 78,7% do contínuo linear.
  A φ = −0,1 a rampa 0,10 captura 63,7%
  (US$ 87.348,36) contra 69,8% do binário e 33,4%
  do contínuo; larguras maiores diluem de novo
  (0,15: 57,2%; 0,20: 49,0%). Largura menor é
  captura maior, monotonicamente: o limite é o
  binário.
- **φ ≥ 0: a dose fica no meio, como prometido.**
  A φ = 0 o λ médio é 0,65 (rampa 0,10), 0,69
  (0,15) e 0,73 (0,20), entre os 0,55 do binário e
  os 0,84 do contínuo; a φ = +0,1, 0,79/0,83/0,86
  contra 0,72 do binário e 0,93 do contínuo.
  Diferenças de NAV aqui são da ordem do ruído de
  amostragem; o robusto é a dose intermediária.
- **O degrau −0,15 é o extremo oposto.** Melhor
  dose onde φ ≥ 0 (λ médio 0,82 a φ = 0, 0,94 a
  φ = +0,1) e melhor saída na troca para momentum
  (81,5% de captura), mas captura só 32,1% a
  φ = −0,1 e 91,7% a φ = −0,4: exigir evidência
  forte antes de ligar cobra o prêmio do φ pequeno,
  que a T96 mostrou existir.
- **Trocas: a rampa é a mais equilibrada.** Rampa
  0,10 captura 66,8% na troca para momentum e
  66,0% na contrária; o contínuo ganha a primeira
  (77,3%) e perde a segunda (48,9%), o binário faz
  61,7%/65,4% e o degrau, 81,5%/53,4%. Nenhuma
  regra domina os dois sentidos; a rampa 0,10 é a
  única sem um sentido fraco abaixo de ~65%.

## Leitura

A rampa curta não quebra a fronteira da T96; ela
**anda sobre ela** com um botão só (a largura).
Largura 0,10 fica perto do binário em captura
(97,5%/63,7% contra 99,1%/69,8%), melhora a dose
onde φ ≥ 0 (λ médio 0,65–0,79 contra 0,55–0,72) e
equilibra as trocas — é o compromisso mais
defensável da família até aqui, se λ adaptativo
entrar. Mas continua compromisso: contra o
contínuo linear ela devolve dose, contra o binário
ela devolve captura, e o degrau mostra que empurrar
o limiar para −0,15 troca o prêmio do φ pequeno
por dose limpa. E nada disto dispensa o M9: sem
medir nível e troca de φ, largura nenhuma tem base.
Nada disto decide a Fase 2; prepara a decisão junto
da T26, T36, T90–T96 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ são grade, não
estimativa; larguras {0,10; 0,15; 0,20} sem
varredura fina nem janela 60; troca de regime é
degrau único no dia 45, histórico prévio de 90 dias
no φ inicial é generoso; medianas de 2.000 caminhos
têm erro de amostragem e diferenças abaixo de
~0,5% não são ranking (os sinais a φ ≥ 0 são dose,
não NAV); NAV bruto de funding/custos, piso zero,
liquidação C1 não modelada além do zero do NAV
bruto; giro da rampa fica entre o do binário e o do
contínuo (ver CSV), sem custo de troca de λ
precificado além do giro do próprio reset.
