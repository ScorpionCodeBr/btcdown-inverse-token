# Tese 92 — λ assimétrico: a catraca de segurança fica com as duas fronteiras boas e vende o crash

Data: 2026-12-13. Números de
`simulation/sim_t92_lambda_assimetrico.py` (self-checks OK),
cenário 105 cruza os mesmos números. Nada aplicado ao
contrato. Sem deploy, sem dinheiro real.

## A pergunta

A T91 deixou a ressalva aberta: λ dependente de estado
(maior perto da fronteira) não foi medido. O λ fixo trocava
decay lateral por beta defasado e morte mais cedo na alta
suave. A pergunta desta rodada: dá para ter o desconto sem
a morte — λ que depende do sinal do dia ou do estado do
beta?

Três regras sobre o mesmo modelo de delta da T91:

- **Catraca de segurança:** λ=1 após dia de alta (fecha o
  sobre-hedge), λ=0,5 após dia de queda.
- **Inversa:** λ=1 após queda, λ=0,5 após alta.
- **Gatilho de beta:** λ=1 se o beta pré-reset ≥ 1,25,
  senão λ=0,5.

## Os números

- **A catraca fica com as duas fronteiras boas.** Alta
  suave de +10%/dia por 30 dias: US$ 3.815,20, exatamente
  o λ=1 (a T91 morria mais cedo com λ fixo). Alta de
  +2%/dia: US$ 49.093,59, também o λ=1. E crash de −50%
  seguido de recuperação de +100%: US$ 45.000,00, como o
  λ=0,5 — onde o λ=1 zerava. O beta após dia de +10%
  volta a 1,0000; o defasado só resta do lado da queda
  (0,9091 após −10%).
- **O preço é a composição da queda.** Queda de −2%/dia:
  US$ 159.722,92 (o λ=0,5) contra US$ 163.022,54 do λ=1.
  Queda de −10%/dia por 30 dias: US$ 1.074.988,28 contra
  US$ 1.570.446,20 — a catraca vende um terço do payoff
  do crash sustentado para comprar as duas sobrevivências.
  No lateral ida e volta ela fica no meio: US$ 77.758,34
  (−13,60%), entre os US$ 68.345,29 do λ=1 e os
  US$ 81.807,09 do λ=0,5, com giro de 55,03% do cheio.
- **A inversa é o pior dos dois mundos.** Crash+recuperação
  zera (como o λ=1) e a alta suave rende como o λ=0,5
  (US$ 1.216,11). Assimetria tem lado certo: o lado que
  mata é o sobre-hedge depois da alta, não o sub-hedge
  depois da queda.
- **Gatilho de beta é gatilho de retorno disfarçado.** O
  beta pré-reset partindo do −1x é (1+r)/(1−r), função só
  do retorno do dia: o limiar 1,25 equivale a r ≥ +11,11%.
  No lateral ±10% ele nunca dispara (beta pré 1,2222) e o
  resultado é o λ=0,5 puro, US$ 81.807,09 — desconto
  integral. Na alta suave de +10%/dia o gap acumulado
  empurra o beta pré acima de 1,25 nos dias seguintes e o
  NAV fecha em US$ 3.166,59, perto dos US$ 3.815,20 do
  λ=1. Nos caminhos à mão, o gatilho compra quase toda a
  proteção da catraca sem pagar o decay extra do lateral.

## Leitura

λ dependente de estado não é almoço grátis, é escolha de
qual payoff vender: a catraca vende a composição do crash
sustentado; o gatilho vende simplicidade (um limiar a
calibrar, que em retornos mistos deixa de ser limpo). Para
o projeto: (1) se alguma variante usar λ<1, a forma
defensável é assimétrica para o lado da alta — λ fixo e λ
inverso estão dominados nos caminhos medidos; (2) o
material teria que declarar o beta defasado só do lado da
queda e o payoff de crash reduzido, ao lado do decay
menor; (3) nada disto decide a Fase 2 — prepara a decisão
junto da T26, T36, T90, T91 e do pacote §10, e o limiar do
gatilho, se houver, pede série real (M9).

## Ressalvas

Caminhos à mão sem série real (M9): retornos limpos e
repetidos fazem o gatilho parecer melhor do que seria com
retornos mistos, onde o beta pré-reset carrega o gap
acumulado de dias anteriores e o limiar vira parâmetro
sensível. Grade λ ∈ {0,5; 1} e um único limiar (1,25) sem
varredura. NAV bruto de funding e custos internos, salvo
o giro; piso zero do desenho base; liquidação do short
(fronteira C1) não modelada além do zero do NAV bruto.
Modelo de delta exato para o vault base, sem margem de
manutenção. Sinal do dia conhecido no reset (o keeper
executa depois do fechamento) — sem lookahead, mas a
execução real tem latência e o sinal pode virar entre
fechamento e trade.
