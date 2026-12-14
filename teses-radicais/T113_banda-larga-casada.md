# Tese 113 — Banda larga sem espera, chamadas casadas

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t113_banda_larga_casada.py`
> (semente fixa 113), cenário 126 cruza os mesmos.

## A pergunta

A T112 mostrou que o limiar ótimo da espera desce
até 0 (adiar sempre 1 dia, teto 30%): a F̄ = 50 o
ganho vem de chamar 19–20 vezes em 90 dias contra
38–39 da BT3, pagando F médio/chamada maior que o
limiar 1,0× — cadência de reset mais lenta, não
timing de gas. Se é cadência, uma regra simples sem
espera e sem cotação de gas em tempo real, com o
mesmo número de chamadas, empata ou vence?

## O desenho medido

Limiar 0/teto 30% (BT3E1) e o platô da T111
(1,0×/20%) contra, sem espera: banda-trade larga
BT4,5/BT6/BT9 (4,5%/6%/9% do NAV), banda-delta
larga BD9/BD12/BD18 (T108) e cadência fixa de
calendário CAD2/CAD3 (a banda de 3% só é checada a
cada 2/3 dias) e CAD2LIVRE (reset a cada 2 dias
sem banda), tudo com W10L10. Referências BT3, L1
diário e oráculo BT3. Gas LIN (F ∝ |r|) e QUAD
(F ∝ r²) da T109, F̄ ∈ {10; 50} US$/chamada,
c = 10 bps sobre |trade|, formas GEOM, MIN25 e
FIXO (média 30 dias, φ = −0,4/+0,4), 2.000
caminhos AR(1) de 90 dias por forma (σ = 3,5%/dia,
histórico prévio de 90 dias, fase inicial
aleatorizada 0–60 dias, NAV inicial US$ 90.000).
Chamadas medianas em 90 dias: BT3 38, limiar 0 20,
BT6 21, BD12 20, CAD2 23–24, BT9 14, BD18 11,
CAD2LIVRE 45. Trocas medianas 3 nas três formas;
fração mediana de dias φ<0 de 50,0% nas três.

## Os números

- **Com chamadas casadas, a banda empata — e é
  mais simples.** BT6 (21 chamadas) contra limiar
  0/teto 30% (20) a F̄ = 50: vence 3 das 6
  combinações modo × forma, diferença de NAV
  mediano entre −US$ 463,37 e +US$ 455,78 — empate
  dentro do ruído. Mas o empate vem com desvio
  médio carregado menor (5,8–6,0% do NAV contra
  6,4–6,6%), fração de caminhos vencendo o L1
  maior (83,5–90,9% contra 80,2–88,7%) e nenhuma
  dependência de cotação de gas em tempo real. O
  preço é F médio/chamada de 1,52–1,84×F̄ contra
  0,97–1,01×F̄ da espera: a banda chama nos dias
  caros (é o prêmio da T109, maior quanto mais
  larga) e mesmo assim empata, porque o NAV bruto
  dela é maior (custo zero: BT6 US$ 88.798,97/
  86.475,23/88.068,65 contra BT3 US$ 88.378,99/
  86.317,99/88.086,35 em GEOM/MIN25/FIXO — parte do
  ganho é dose de λ, não economia de custo).
- **BT9 vence a espera chamando menos ainda.** Com
  14 chamadas e desvio médio de 7,1–7,3%, a BT9
  ganha do limiar 0 em 5 das 6 combinações a
  F̄ = 50 (−US$ 19,63 a +US$ 769,67) e da BT3 em
  US$ 1.224,12–1.691,60. O ótimo de largura segue
  na borda da grade: BT12/BT15 não foram medidos, e
  desvio médio acima de 7% cobra a pergunta da
  promessa (teto de desvio exige keeper intradia,
  T108).
- **Banda-delta e calendário perdem.** BD12, com
  exatamente as mesmas 20 chamadas, perde do limiar
  0 em 5 das 6 combinações a F̄ = 50 (−US$ 802,85 a
  +US$ 47,39) — confirma a T108: o gatilho sobre o
  trade domina o gatilho sobre o desvio. CAD2 perde
  em 4 das 6 (−US$ 591,04 a +US$ 49,52) chamando
  mais (23–24×) e CAD3/CAD2LIVRE são piores: nem
  toda cadência lenta serve, importa *quando* a
  chamada acontece — a banda espera o desvio
  acumular, o calendário não.
- **A F̄ = 10 a banda larga vence e a espera perde
  — a largura de 3% é que está em questão.**
  BT4,5/BT6/BT9 ganham da BT3 nas 6 combinações a
  F̄ = 10 (+US$ 149,02 a +US$ 475,38 de NAV
  mediano), enquanto limiar 0 perde nas 6
  (−US$ 48,60 a −US$ 552,59), como na T112.
  Alargar a banda não é só remédio para F alto:
  nesta grade, 3% é estreita demais mesmo com gas
  barato — ressalva de dose acima: parte é o NAV
  bruto maior da banda larga, não custo.

## Leitura

A comparação que a T112 pediu está respondida no
sentido da simplicidade: com chamadas casadas, a
banda-trade larga (BT6) empata com o keeper
paciente no limite (limiar 0), com desvio menor,
fração de vitória maior e sem ler gas em tempo
real; BT9 vai além chamando 14 vezes. O keeper
paciente só se justificaria se o timing de gas
(limiar 1,0×, F médio/chamada 0,85–0,92×F̄)
somado à banda larga vencesse a banda larga
sozinha — combinação não medida. Candidato
provisório passa a ser largura de banda como eixo
principal (BT6–BT9, casada ao F do M4 e ao teto de
desvio da promessa), espera como refinamento
opcional. Nada disto decide a Fase 2; prepara a
decisão junto da T26, T36, T90–T112 e do pacote
§10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/c, a forma
da correlação (LIN/QUAD determinística em |r| do
dia) e as larguras/cadências são grade, não
estimativa nem cotação de keeper/gas (M4) —
BT12/BT15, banda larga com espera, BD18 com teto
de desvio e c ≠ 10 bps fora da grade; a espera
diária é proxy pessimista da espera intradia (gas
real cai em horas, e o keeper pode fatiar a
chamada); vencedor de grade tem viés de seleção e
medianas de 2.000 caminhos têm erro de amostragem
— diferenças abaixo de ~0,5% não são ranking, e o
empate BT6 × limiar 0 é exatamente esse caso;
parte do ganho da banda larga é dose de λ (NAV
bruto maior), não economia de custo, e pode não
sobreviver a outra janela/largura de rampa;
funding fora do NAV; se a chamada diária já
acontece por outro motivo, o F marginal é ~zero e
alargar a banda só custa desvio; fronteira de
liquidação com delta derivado não medida além do
desvio médio; captura é razão de medianas contra
oráculo sem espera; piso zero, liquidação C1 não
modelada além do zero do NAV.
