# Tese 111 — Limiar e teto da espera pelo gas

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t111_limiar_teto_espera.py`
> (semente fixa 111), cenário 124 cruza os mesmos.

## A pergunta

A T110 mediu o keeper paciente com um único par
arbitrário — limiar 1,5×F̄, teto de desvio de 20% do
NAV — e ressalvou que nenhum dos dois foi varrido.
O par importa, ou qualquer espera de 1 dia serve?
E algum par resgata a espera com F̄ baixo, onde a
T110 achou perda em todas as células?

## O desenho medido

BT3E1 (banda-trade de 3%, W10L10, espera máxima de
1 dia) em grade completa: limiar ∈ {1,0; 1,25; 1,5;
2,0; 3,0}×F̄ × teto ∈ {10%; 20%; 30%} do NAV,
contra BT3 sem espera, L1 diário e oráculo BT3.
Gas LIN (F ∝ |r|) e QUAD (F ∝ r²) da T109,
F̄ ∈ {10; 50} US$/chamada, c = 10 bps sobre |trade|
(a célula onde a T110 achou o sinal), formas GEOM,
MIN25 e FIXO (média 30 dias, φ = −0,4/+0,4), 2.000
caminhos AR(1) de 90 dias por forma (σ = 3,5%/dia,
histórico prévio de 90 dias, fase inicial
aleatorizada 0–60 dias, NAV inicial US$ 90.000).
Espera diária como proxy pessimista da espera de
horas, como na T110. Chamada "cara" é medida sempre
contra 1,5×F̄, qualquer que seja o limiar da regra.
Trocas medianas 3 nas três formas; fração mediana
de dias φ<0 de 50,0%/50,0%/50,6%.

## Os números

- **O ótimo está na borda inferior do limiar.** A
  F̄ = 50, a melhor célula das 15 é limiar 1,0× nas
  seis combinações (modo × forma): teto 30% em
  quatro, teto 20% em duas. Limiar 1,0×/teto 20%
  ganha da BT3 em US$ 494,86–811,58 de NAV mediano
  nas seis; limiar 1,0×/teto 30%, em
  US$ 443,33–1.180,94. O par da T110 (1,5×/20%)
  ganha só US$ 115,26–241,64 sob LIN — deixa metade
  ou mais do ganho na mesa — mas fica perto do topo
  sob QUAD (US$ 690,71–979,28), onde a cauda do gas
  é gorda e quase todo o prêmio está nos dias
  extremos. Limiar 1,25×/teto 20% é o meio-termo
  (US$ 201,46–896,94).
- **O teto é interruptor, não ajuste fino.** Com
  teto de 10%, a espera quase não acontece
  (2–3 adiamentos medianos a limiar 1,5×, desvio
  médio 4,2–4,3% contra ~4,0% da BT3) e o ganho a
  F̄ = 50 some (−US$ 59,14 a +US$ 175,92): o desvio
  pré-chamada típico já nasce acima de 10% do NAV,
  então o teto chama na hora quase sempre. De 20%
  para 30% o ganho sobe sob QUAD e fica misto sob
  LIN, ao preço de desvio médio carregado de
  5,7–6,0% (limiar 1,0×) e desvio pré-chamada de
  até 30% do NAV — mais perto da fronteira de
  liquidação durante a espera.
- **Limiar alto desliga a espera sob LIN, não sob
  QUAD.** A limiar 3,0×/teto 20% e F̄ = 50, o ganho
  sob LIN é ~zero (−US$ 59,82 a +US$ 29,96, zero
  adiamentos medianos) e sob QUAD ainda é
  US$ 292,33–450,89 (4 adiamentos): esperar só os
  dias de gas extremo já captura boa parte do
  prêmio quando a correlação é quadrática.
- **Nenhum par resgata F̄ baixo.** A F̄ = 10, só
  3 das 90 células (15 pares × 2 modos × 3 formas)
  têm NAV mediano acima da BT3, nenhuma acima de
  US$ 100, e 72 perdem mais de US$ 100 — as
  positivas são ruído de mediana em teto 10%
  (espera quase desligada). Limiar 1,0×/teto 20%
  perde US$ 206,59–689,74 e /teto 30% perde
  US$ 443,25–888,47: quanto mais paciente, pior.
  A perda da T110 a F̄ = 10 não era calibração
  errada; é escala, como ela concluiu.
- **A mecânica do limiar 1,0×.** Adia 13–18 vezes
  (mediana) a F̄ = 50, chama 26–29 vezes contra
  38–39 da BT3, paga F médio de 0,68–0,92×F̄ por
  chamada e carrega desvio médio de 5,46–6,02%
  contra ~4,0%. A captura passa de 100% contra o
  oráculo sem espera sob QUAD/teto 30%
  (101,3–104,1%) — mede a régua, como na T106/T110.
  E a fração de caminhos vencendo o L1 não sobe
  junto com a mediana (ex.: GEOM/LIN 80,3% a
  1,0×/20% contra 86,6% da BT3): paciência troca
  custo certo por variância de desvio.

## Leitura

Se a espera entrar no desenho (decisão condicionada
ao F do M4, T110), o limiar não deve ser 1,5× por
inércia: 1,0–1,25× com teto de 20% captura quase
todo o ganho medido sem empurrar o desvio
pré-chamada para 30% do NAV, e teto de 10% equivale
a não esperar. Mas o vencedor da grade é seleção
entre 15 células sobre medianas ruidosas — o que a
grade sustenta é um platô (limiar baixo, teto
≥ 20%), não o ponto exato; e o ótimo na borda
inferior pede limiar < 1,0× na próxima varredura
antes de fixar qualquer valor. Nada disto decide a
Fase 2; prepara a decisão junto da T26, T36,
T90–T110 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/c, a forma
da correlação (LIN/QUAD determinística em |r| do
dia) e a grade limiar × teto são grade, não
estimativa nem cotação de keeper/gas (M4) — limiar
< 1,0×, teto > 30%, banda BD12 com espera e
c ≠ 10 bps fora da grade; a espera diária é proxy
pessimista da espera intradia (gas real cai em
horas, com componente próprio e defasagem, e o
keeper pode fatiar a chamada); vencedor de grade
tem viés de seleção e medianas de 2.000 caminhos
têm erro de amostragem — diferenças abaixo de
~0,5% não são ranking; funding fora do NAV; se a
chamada diária já acontece por outro motivo, o F
marginal é ~zero e esperar não economiza nada;
fronteira de liquidação com delta derivado durante
a espera não medida além do teto; captura é razão
de medianas contra oráculo sem espera; piso zero,
liquidação C1 não modelada além do zero do NAV.
