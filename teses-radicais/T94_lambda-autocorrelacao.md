# Tese 94 — λ sob autocorrelação: o sinal decide, o ótimo é de canto

Data: 2026-12-13. Números de
`simulation/sim_t94_lambda_autocorrelacao.py`
(self-checks OK, semente fixa 94), cenário 107 cruza
os mesmos números. Nada aplicado ao contrato. Sem
deploy, sem dinheiro real.

## A pergunta

A T93 mediu λ parcial e catraca sob retornos iid e
deixou a ressalva explícita: sem autocorrelação. Esta
rodada roda λ ∈ {0; 0,25; 0,5; 0,75; 1} e a catraca
da T92 sobre 2.000 caminhos sintéticos de 90 dias por
regime, com log-retornos AR(1) de σ incondicional
fixo (3,5%/dia; grade de 7%/dia nos extremos) e
φ ∈ {−0,4; −0,2; 0; +0,2; +0,4}. A autocorrelação
amostral de lag 1 confere com o φ da grade em todos
os regimes (self-check). λ=0 é a fronteira sem reset
(quantidade fixa), não um produto.

## Os números

- **φ=0 replica a T93: quase nada.** Medianas de
  90 dias entre US$ 86.098,55 (λ=0,5) e US$ 86.486,76
  (λ=0,25), com λ=1 em US$ 86.099,88 e catraca em
  US$ 86.377,25 (vence o λ=1 em 59,10% dos caminhos).
  Sem autocorrelação, λ não é ganho de NAV.
- **φ<0 (reversão): a mediana cai monotonicamente
  com λ.** A φ=−0,4: λ=0,25 US$ 90.446,44, λ=0,5
  US$ 89.046,92, λ=0,75 US$ 87.506,91, λ=1
  US$ 85.785,77 — o λ=0,25 fica +5,43% acima do
  cheio e vence em 99,60% dos caminhos; a catraca
  (US$ 88.037,44) vence em 99,85%. A φ=−0,2 o efeito
  já é claro (λ=0,5 vence 95,25%; catraca 93,50%).
  Na grade de vol alta (σ=7%/dia, φ=−0,4) ele explode:
  λ=0,25 US$ 90.606,67 contra US$ 72.543,33 do λ=1
  (+24,90%).
- **φ>0 (momentum): o sinal inverte, também
  monotonicamente.** A φ=+0,4: λ=0,25 US$ 79.441,13,
  λ=0,5 US$ 81.949,71, λ=0,75 US$ 84.622,15, λ=1
  US$ 86.553,79 — o λ=1 é o melhor da grade, o λ=0,5
  vence em só 0,05% dos caminhos e a catraca
  (US$ 84.585,73) em 2,95%. A φ=+0,2 a catraca já
  vence só 17,35%. Na vol alta com φ=+0,4, λ=0,5
  entrega US$ 59.254,83 contra US$ 74.670,11 do cheio
  (−20,64%) e λ=0,25 cai para US$ 49.698,30.
- **Não há λ interior ótimo.** Excluída a fronteira
  λ=0, a mediana é monótona em λ em todos os regimes
  com φ≠0: o ótimo é de canto (λ baixo se φ<0, λ=1
  se φ>0) e o canto troca com o sinal de φ. λ=0,5
  não é "meio-termo seguro": é metade da aposta nos
  dois sentidos.
- **A mediana do λ=0 mente.** Ela é a maior em vários
  regimes (US$ 95.197,59 a φ=−0,4; US$ 108.039,52 a
  φ=0 com σ=7%), mas zera em 2,90% dos caminhos a
  φ=0, 10,85% a φ=+0,4 e 33,15% a φ=+0,4 com
  σ=7%/dia — quantidade fixa sem reset é short nu com
  fronteira terminal, não eficiência.

## Leitura

λ parcial é aposta de autocorrelação, não parâmetro
de qualidade: ele só paga se os retornos diários do
BTC tiverem φ negativo de forma estável e mensurável,
e cobra caro se φ for positivo. A pergunta que decide
a T91/T92/T93 não é "qual λ?", é "qual é o φ real, em
que janela, com que estabilidade?" — medição M9 em
série real, antes de qualquer λ<1 em variante. Sem
essa medição, o reset cheio (λ=1) segue sendo a
definição honesta do −1x, e a catraca só entra com φ
negativo demonstrado e o rótulo de aposta declarado.
Nada disto decide a Fase 2; prepara a decisão junto
da T26, T36, T90, T91, T92, T93 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ são grade, não
estimativa — φ=±0,4 diário é grade larga de estresse,
não afirmação sobre o BTC; sem cauda gorda,
agrupamento de volatilidade, gap de fim de semana
nem mudança de regime dentro do caminho (φ fixo por
90 dias é a simplificação central). Medianas e
frequências de 2.000 caminhos têm erro de amostragem;
a monotonicidade e as frequências extremas
(99,85%/2,95%) estão muito acima desse ruído, mas
diferenças abaixo de ~0,5% não são ranking fino. NAV
bruto de funding e custos internos; piso zero do
desenho base; liquidação do short (fronteira C1) não
modelada além do zero do NAV bruto.
