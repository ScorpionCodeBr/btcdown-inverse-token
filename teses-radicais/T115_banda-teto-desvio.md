# Tese 115 — Banda larga com teto de desvio (gatilho OR)

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t115_banda_teto_desvio.py`
> (semente fixa 115), cenário 128 cruza os mesmos.

## A pergunta

A T114 fechou que quem limita a largura da banda
não é o NAV, é a promessa: BT9 carrega desvio
máximo mediano de 30,5–31,3% do NAV, BT18 de
34,4–35,4% (p90 até 64,3%), e deixou "teto de
desvio com keeper intradia" fora da grade. Antes
do keeper intradia, o híbrido avaliável no
fechamento diário: banda de trade OU teto de
desvio — o keeper chama se |trade-alvo| ≥
banda×NAV **ou** se o desvio pré-chamada
|delta + NAV| ≥ teto×NAV. O segundo gatilho
morde exatamente onde a banda de trade é cega:
com λ baixo, a banda exige desvio ≥ banda/λ
(BT9 com λ = 0,25 só chama com desvio de 36%;
BT12, com 48%). Quanto custa, em NAV e chamadas,
comprar o teto da promessa de volta?

## O desenho medido

BT6/BT9/BT12 com teto de desvio pré-chamada em
{15%; 20%; 25%; 30%} do NAV (12 híbridos), tudo
com W10L10. Referências L1 diário, BT3 e oráculo
BT3. Gas LIN (F ∝ |r|) e QUAD (F ∝ r²) da T109,
F̄ ∈ {10; 50} US$/chamada, c = 10 bps sobre
|trade|, formas GEOM, MIN25 e FIXO (média 30
dias, φ = −0,4/+0,4), 2.000 caminhos AR(1) de
90 dias por forma (σ = 3,5%/dia, histórico prévio
de 90 dias, fase inicial aleatorizada 0–60 dias,
NAV inicial US$ 90.000). Chamadas medianas em
90 dias: BT9 14 → BT9D25 15, BT9D20 16–17,
BT9D15 20; BT12 10 → BT12D20 13, BT12D15 16–17;
BT6 21 → BT6D20 22–23, BT6D15 25. Trocas
medianas 3 nas três formas; fração mediana de
dias φ<0 de 51,1%/50,0%/50,0%.

## Os números

- **O teto entrega a promessa, com vazamento
  conhecido.** Desvio máximo carregado mediano
  (p90) a F̄ = 50: BT9 30,6–31,0% do NAV
  (35,9–36,7%) → BT9D25 24,1–24,2%
  (29,8–31,0%), BT9D20 19,9% (27,4–28,1%),
  BT9D15 17,4–17,7% (25,0–25,9%); BT12
  32,8–33,2% (46,7–46,8%) → BT12D20 19,9%
  (27,4–28,1%). O desvio pós-decisão passa do
  teto nominal (D15 entrega ~17,5%, não 15%)
  porque o trade parcial λ<1 deixa (1−λ) do
  desvio e um salto de um dia atravessa o teto
  antes do fechamento — teto no fechamento não
  é teto intradia nem teto duro.
- **O preço da promessa é modesto e cai com o
  teto.** BT9D20 contra BT9: −US$ 84,33 a
  −US$ 252,20 de NAV mediano a F̄ = 10 e
  −US$ 214,34 a −US$ 521,16 a F̄ = 50 (LIN/QUAD
  × 3 formas), chamando 16–17× contra 14×.
  BT9D25 custa −US$ 51,07 a −US$ 441,96 por
  desvio máximo ~24%; BT9D15, −US$ 282,12 a
  −US$ 1.025,26 por ~17,5%. Em troca, a fração
  vencendo o L1 sobe com o teto (BT9D15
  88,2–93,3% a F̄ = 50 contra 85,6–89,3% da
  BT9): NAV mediano um pouco menor, delta mais
  fiel e resultado mais confiável.
- **BT12D20 domina a BT6 a F alto.** A
  F̄ = 50, BT12D20 (13 chamadas, desvio máximo
  19,9%) ganha da BT6 (21 chamadas, 23,2%) em
  NAV nas 6 células modo × forma (+US$ 80,05 a
  +US$ 412,02) — mais NAV, menos chamadas, menos
  desvio. A F̄ = 10 o sinal inverte em 5 das 6
  células (−US$ 475,02 a +US$ 38,51): sem custo
  de chamada, a dose de λ da banda mais estreita
  vale mais que o teto. Contra a BT9 sem teto,
  BT12D20 perde −US$ 90,86 a −US$ 337,09 a
  F̄ = 50 comprando 11 pontos de desvio máximo.
- **Teto acima de banda/λ_min é decorativo.**
  BT6D25 e BT6D30 são idênticas à BT6 em todas
  as células (NAV, chamadas e desvio iguais):
  com λ ≥ 0,25, a BT6 já chama com desvio de no
  máximo 0,06/0,25 = 24% do NAV, então teto de
  25%+ nunca morde. A regra de desenho é
  teto < banda/0,25, ou o segundo gatilho não
  existe.

## Leitura

O candidato provisório deixa de ser "BT6–BT9
conforme o F" e vira um par (banda, teto)
casado ao F do M4 e ao desvio que a promessa
tolera: BT9D20–BT9D25 se o teto prometido é
~20–24% de desvio máximo mediano, BT12D20 se
o F real for alto (domina a BT6 nos três
eixos), BT6 pura só se o F for baixo e ~23%
de desvio máximo for aceitável sem segundo
gatilho. A espera continua fora (T114). Nada
disto decide a Fase 2; prepara a decisão junto
da T26, T36, T90–T114 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/c, a
forma da correlação (LIN/QUAD determinística em
|r| do dia) e bandas/tetos são grade, não
estimativa nem cotação de keeper/gas (M4) —
teto com keeper intradia de verdade (checagem
subdiária, que limitaria o pico e não só o
fechamento), teto < 15%, BT15/BT18 com teto,
reset total (λ = 1) só no gatilho de teto e
c ≠ 10 bps fora da grade; vencedor de grade tem
viés de seleção e medianas de 2.000 caminhos
têm erro de amostragem — diferenças abaixo de
~0,5% não são ranking (a dominância BT12D20 ×
BT6 a F̄ = 50 tem células de +US$ 80,05, dentro
do ruído; o padrão 6/6 é o sinal); desvio
máximo medido só no fechamento diário
pós-decisão, pico intradia e pré-chamada
maiores; parte do ganho da banda larga é dose
de λ, não economia de custo, e pode não
sobreviver a outra janela/largura de rampa;
funding fora do NAV; se a chamada diária já
acontece por outro motivo, o F marginal é ~zero
e o teto só custa NAV; fronteira de liquidação
com delta derivado não medida além do desvio;
captura é razão de medianas contra oráculo sem
teto; piso zero, liquidação C1 não modelada
além do zero do NAV.
