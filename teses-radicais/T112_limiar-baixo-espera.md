# Tese 112 — Limiar abaixo de 1,0× na espera pelo gas

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t112_limiar_baixo_espera.py`
> (semente fixa 112), cenário 125 cruza os mesmos.

## A pergunta

A T111 varreu limiar × teto da espera e o ótimo
ficou na borda inferior do limiar (1,0×F̄ nas seis
combinações modo × forma), pedindo varredura abaixo
de 1,0× antes de fixar qualquer valor. O ganho
continua crescendo com mais paciência — e, se
continua, a espera ainda é timing de gas ou virou
outra coisa?

## O desenho medido

BT3E1 (banda-trade de 3%, W10L10, espera máxima de
1 dia) em grade: limiar ∈ {0; 0,5; 0,75; 1,0;
1,25}×F̄ × teto ∈ {20%; 30%; 40%} do NAV, contra
BT3 sem espera, L1 diário e oráculo BT3. Limiar 0 é
o limite: adia sempre 1 dia (salvo teto), ou seja,
reset em dias alternados no máximo. Gas LIN
(F ∝ |r|) e QUAD (F ∝ r²) da T109, F̄ ∈ {10; 50}
US$/chamada, c = 10 bps sobre |trade|, formas
GEOM, MIN25 e FIXO (média 30 dias, φ = −0,4/+0,4),
2.000 caminhos AR(1) de 90 dias por forma (σ =
3,5%/dia, histórico prévio de 90 dias, fase inicial
aleatorizada 0–60 dias, NAV inicial US$ 90.000).
Espera diária como proxy pessimista da espera de
horas, como na T110/T111. Chamada "cara" medida
sempre contra 1,5×F̄. Trocas medianas 3 nas três
formas; fração mediana de dias φ<0 de
48,9%/50,0%/50,0%.

## Os números

- **O ótimo desce até o limite.** A F̄ = 50, a
  melhor das 15 células é limiar 0 em quatro das
  seis combinações modo × forma (GEOM/LIN teto 40%,
  FIXO/LIN teto 30%, MIN25/QUAD teto 40%, FIXO/QUAD
  teto 30%), limiar 0,5× em uma (MIN25/LIN, teto
  30%) e 0,75× em uma (GEOM/QUAD, teto 40%).
  Limiar 0/teto 30% ganha da BT3 em US$ 705,46–
  1.307,89 (LIN) e US$ 1.028,95–1.388,96 (QUAD) de
  NAV mediano; limiar 0/teto 20%, em US$ 626,66–
  1.144,44 (LIN) e US$ 722,68–1.113,06 (QUAD).
  Contra o platô da T111 (1,0×/20%: US$ 406,23–
  814,65 LIN, US$ 706,81–967,36 QUAD nesta
  semente), baixar o limiar até 0 soma algumas
  centenas de dólares de mediana a F̄ = 50.
- **Mas não é timing de gas: é chamar menos.**
  Limiar 0 paga F médio por chamada de 0,94–
  1,22×F̄ — mais caro por chamada que limiar 1,0×
  (0,65–0,92×F̄) e perto da BT3 sem espera
  (1,35–1,51×F̄) só porque adia também os dias
  baratos. O ganho vem de chamar 19–20 vezes em 90
  dias contra 38–39 da BT3 e 26–29 do limiar 1,0×:
  no limite, "esperar o gas" degenera em banda
  efetiva mais larga / reset mais lento, o eixo da
  T106–T108, não o da T109–T111. A comparação que
  falta é limiar 0 contra banda larga sem espera
  (BT6/BD12) com o mesmo número de chamadas.
- **O preço é desvio e variância.** Limiar 0 carrega
  desvio médio de 6,1–6,6% do NAV contra ~4,0% da
  BT3 e 5,4–5,7% do limiar 1,0×/teto 20%, com
  desvio pré-chamada de até 30–40% do NAV nos tetos
  que vencem — mais perto da fronteira de
  liquidação durante a espera. E a fração de
  caminhos vencendo o L1 cai junto (ex.: GEOM/LIN
  80,4% a 0/40% contra 84,6% da BT3; FIXO/LIN 87,3%
  contra 90,8%): mediana maior, cauda pior.
- **Teto 30% basta; 40% é ruído.** De 20% para 30%
  o ganho sobe de forma consistente no limiar baixo;
  de 30% para 40% o sinal mistura (melhor célula ora
  em 30%, ora em 40%, diferenças abaixo de ~US$ 92),
  ao preço de desvio pré-chamada maior. Como na
  T111, o teto é interruptor com platô, não ajuste
  fino — e o platô útil fecha em 30%.
- **F̄ baixo: zero de 90.** A F̄ = 10, nenhuma das
  90 células (15 pares × 2 modos × 3 formas) vence
  a BT3; a melhor perde US$ 128,97 e a pior, US$
  815,74. A T111 achou 3 de 90 positivas por ruído
  em teto 10% (espera desligada); nesta grade, sem
  teto de desligamento, a espera a F̄ baixo perde
  sempre, e quanto mais paciente, pior. A conclusão
  de escala da T110/T111 fica fechada.

## Leitura

Se a espera entrar no desenho (decisão condicionada
ao F do M4, T110), o limiar não tem ótimo interior
nesta grade: desce até 0, onde a regra deixa de ser
sobre gas e vira cadência de reset. Isso muda a
pergunta de desenho — antes de adotar "keeper
paciente", comparar limiar 0/teto 30% contra banda
larga sem espera com chamadas casadas (T108), porque
se a banda larga empata, ela é mais simples e não
depende de cotação de gas em tempo real. O platô
candidato provisório é limiar 0–0,75×, teto 30%,
aceitando desvio médio ~6% e fração de vitória
menor; vencedor de grade sobre medianas ruidosas
segue sendo platô, não ponto. Nada disto decide a
Fase 2; prepara a decisão junto da T26, T36,
T90–T111 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/c, a forma
da correlação (LIN/QUAD determinística em |r| do
dia) e a grade limiar × teto são grade, não
estimativa nem cotação de keeper/gas (M4) — banda
larga sem espera com chamadas casadas, BD12 com
espera e c ≠ 10 bps fora da grade; a espera diária
é proxy pessimista da espera intradia (gas real cai
em horas, com componente próprio e defasagem, e o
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
