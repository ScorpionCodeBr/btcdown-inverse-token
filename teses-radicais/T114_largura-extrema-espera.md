# Tese 114 — Largura extrema e banda larga com espera

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t114_largura_extrema_espera.py`
> (semente fixa 114), cenário 127 cruza os mesmos.

## A pergunta

A T113 deixou duas bordas abertas: o ótimo de
largura parou na borda da grade (BT9 vence
chamando 14 vezes; BT12/BT15 não medidos) e a
combinação banda larga + espera (timing de gas
limiar 1,0×/teto 20% da T111, ou limiar 0/teto 30%
da T112) nunca foi medida — era a condição para o
keeper paciente se justificar como refinamento.
E a pergunta da promessa ficou só no desvio médio:
qual é o desvio máximo carregado de cada largura?

## O desenho medido

BT3/BT6/BT9/BT12/BT15/BT18 sem espera e
BT6/BT9/BT12 com espera de 1 dia nos pares
1,0×/20% e (BT6/BT9) 0/30%, tudo com W10L10.
Referências L1 diário e oráculo BT3. Gas LIN
(F ∝ |r|) e QUAD (F ∝ r²) da T109, F̄ ∈ {10; 50}
US$/chamada, c = 10 bps sobre |trade|, formas
GEOM, MIN25 e FIXO (média 30 dias, φ = −0,4/+0,4),
2.000 caminhos AR(1) de 90 dias por forma
(σ = 3,5%/dia, histórico prévio de 90 dias, fase
inicial aleatorizada 0–60 dias, NAV inicial
US$ 90.000). Chamadas medianas em 90 dias: BT3
38–39, BT6 21, BT9 14, BT12 10, BT15 7–8, BT18 6.
Desvio máximo carregado = máximo, no fechamento
diário e pós-decisão, de |delta + NAV|/NAV no
caminho (mediana e p90 entre caminhos). Trocas
medianas 3 nas três formas; fração mediana de dias
φ<0 de 50,0% nas três.

## Os números

- **O NAV bruto tem pico interior em BT9–BT12; o
  líquido a F̄ = 50 não.** Sem custo, BT9
  (US$ 86.592,54/86.416,26/85.401,97 em
  GEOM/MIN25/FIXO) e BT12 (US$ 86.321,66/
  86.489,13/85.259,90) disputam o pico e BT18 já
  cai (US$ 86.074,76/86.201,99/85.147,69). A
  F̄ = 10 o pico líquido segue em BT9–BT12
  (+US$ 522,04 a +US$ 749,79 sobre a BT3). A
  F̄ = 50, porém, o líquido ainda sobe até a
  borda: BT18 ganha da BT3 em US$ 1.853,50–
  2.586,36 chamando 6 vezes — a economia de
  chamadas paga mais que a dose de λ que se perde.
  Ou seja: a F alto, quem limita a largura não é
  o NAV, é a promessa (abaixo).
- **O desvio máximo cobra a largura.** Mediana do
  desvio máximo carregado (p90): BT3 16,0–16,4%
  do NAV (23,0–23,4%), BT6 23,2–23,3%
  (28,7–29,0%), BT9 30,5–31,3% (35,9%), BT12
  32,3–33,3% (46,6–46,8%), BT18 34,4–35,4%
  (61,7–64,3%), com desvio médio de 9,8–10,0% na
  BT18. Nem a BT3 mantém o delta perto de −NAV o
  trimestre inteiro no fechamento diário — teto
  de desvio na promessa exige keeper intradia em
  qualquer largura (T108), e BT12+ carrega, no
  caminho mediano, um terço do NAV de desvio em
  algum fechamento. A fração vencendo o L1 também
  cai com a largura extrema (BT18 76,9–84,3% a
  F̄ = 50 contra 81,2–88,4% da BT9): o NAV mediano
  sobe e a confiabilidade desce.
- **Espera sobre banda larga não se paga.** A
  F̄ = 10, esperar perde da mesma banda sem espera
  nas 30 células (limiar 1,0× e 0, BT6/BT9/BT12,
  LIN/QUAD × 3 formas; −US$ 422,49 a −US$ 979,54
  de NAV mediano). A F̄ = 50, o limiar 1,0× vence
  a própria banda em só 5 das 18 células — o
  timing de gas não sobrevive à banda larga,
  porque a banda já chama raramente e nos dias
  caros (F médio/chamada 1,53–2,17×F̄ sem espera;
  a espera corta para 1,10–1,52×F̄ e mesmo assim
  perde: o desvio extra custa mais que o gas
  economizado). O limiar 0 sobre a BT6 vence a
  BT6 nas 6 células a F̄ = 50 (+US$ 59,39 a
  +US$ 630,82), mas chamando 12 vezes ele é só
  outra cadência — perde da BT9 sem espera, que
  chama 14. É a T112 de novo: espera = cadência
  lenta disfarçada, e a banda faz a cadência
  melhor.

## Leitura

As duas bordas da T113 fecham no mesmo sentido:
largura é o eixo, espera sai do desenho candidato
(nem como refinamento — só voltaria se o F real
do M4 fosse muito maior que US$ 50 nesta escala,
ou se a espera intradia, proxy pessimista aqui,
mudasse o sinal). O candidato provisório fica
BT6–BT9 conforme o F do M4; BT12 só se a promessa
aceitar desvio máximo mediano acima de 30% do
NAV, e BT15/BT18 são economia de chamada comprada
com a promessa — NAV mediano maior, delta longe
do −1x por semanas. A decisão que sobra é de
produto, não de simulação: quanto desvio a
promessa tolera. Nada disto decide a Fase 2;
prepara a decisão junto da T26, T36, T90–T113 e
do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/c, a forma
da correlação (LIN/QUAD determinística em |r| do
dia) e as larguras/esperas são grade, não
estimativa nem cotação de keeper/gas (M4) —
BT24+, espera intradia de verdade, teto de desvio
com keeper intradia e c ≠ 10 bps fora da grade; a
espera diária é proxy pessimista da espera
intradia (gas real cai em horas, e o keeper pode
fatiar a chamada); vencedor de grade tem viés de
seleção e medianas de 2.000 caminhos têm erro de
amostragem — diferenças abaixo de ~0,5% não são
ranking; desvio máximo medido só no fechamento
diário pós-decisão, pico intradia e pré-chamada
maiores; parte do ganho da banda larga é dose de
λ (NAV bruto maior até BT9–BT12), não economia de
custo, e pode não sobreviver a outra janela/
largura de rampa; funding fora do NAV; se a
chamada diária já acontece por outro motivo, o F
marginal é ~zero e alargar a banda só custa
desvio; fronteira de liquidação com delta derivado
não medida além do desvio; captura é razão de
medianas contra oráculo sem espera; piso zero,
liquidação C1 não modelada além do zero do NAV.
