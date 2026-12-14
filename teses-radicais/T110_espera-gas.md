# Tese 110 — Espera pelo gas cair (keeper paciente)

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t110_espera_gas.py`
> (semente fixa 110), cenário 123 cruza os mesmos.

## A pergunta

A T109 mediu o imposto seletivo do gas correlacionado
sobre a banda (F médio/chamada de 1,34–1,51×F̄ na BT3,
até ~2×F̄ na BD12/QUAD) e ressalvou: um keeper que pode
esperar o gas cair paga menos que o modelo, ao custo de
carregar o desvio por mais tempo. A espera paga esse
custo — e a partir de que F̄?

## O desenho medido

Espera modelada na escala diária, proxy pessimista da
espera de horas (o preço anda um dia inteiro com o
delta derivado): BT3E1/BT3E2 e BD12E1 adiam a chamada
por até 1 ou 2 dias quando o gatilho dispara com
F_t > 1,5×F̄, chamando antes se o F cair ao limiar ou
se o gatilho sumir; teto duro de desvio pré-chamada
≥ 20% do NAV chama na hora; vencida a espera, chama ao
F que estiver. Gas LIN (F ∝ |r|) e QUAD (F ∝ r²) da
T109, F̄ ∈ {10; 50} US$/chamada × c ∈ {0; 10} bps
sobre |trade|, formas GEOM, MIN25 e FIXO (média 30
dias, φ = −0,4/+0,4, metade dos dias em cada), 2.000
caminhos AR(1) de 90 dias por forma (σ = 3,5%/dia,
histórico prévio de 90 dias, fase inicial aleatorizada
0–60 dias, NAV inicial US$ 90.000). Regras: L1 diário,
W10L10 BT3/BT3E1/BT3E2, BD12/BD12E1 e oráculo BT3 sem
espera. Trocas medianas 3 e fração mediana de dias
φ<0 de 50,0% nas três formas.

## Os números

- **A espera apaga o prêmio de seleção da T109.** O F
  médio pago por chamada na BT3 cai de 1,34–1,35×F̄
  (LIN) e 1,49–1,51×F̄ (QUAD) para 1,00–1,01×F̄ e
  0,89–0,91×F̄ com E1 — abaixo até do F médio do
  calendário sob QUAD. Na BD12, cai de 1,53–1,55×F̄ /
  1,93–1,97×F̄ para 1,14–1,15×F̄ / 1,21–1,24×F̄. A
  fração de chamadas caras (F_t > 1,5×F̄) cai de
  ~35% para ~11% na BT3 e de ~47% para ~21% na BD12:
  o teto de 20% e a espera vencida ainda forçam
  chamadas caras, mas são minoria.
- **Esperar também apaga chamadas.** BT3E1 adia
  9–10 vezes (mediana) e chama 31–32 vezes contra
  38–39 da BT3 — parte dos gatilhos some no dia
  seguinte e nunca vira chamada; BD12E1 adia 6 vezes
  e chama 17 contra 20. O preço é desvio carregado:
  BT3 3,94–4,01% → 5,15–5,24% em média, BD12
  5,69–5,71% → 6,45–6,54%.
- **A espera só paga com F̄ alto — é pergunta de
  escala.** A F̄ = 50, c = 10 bps, o NAV mediano da
  BT3E1 passa o da BT3 em US$ 323,07–513,70 (LIN) e
  US$ 688,07–940,72 (QUAD); BD12E1 passa a BD12 em
  até US$ 524,43 (LIN) e US$ 265,26–783,43 (QUAD),
  com duas células LIN perto de zero (+US$ 7,14
  MIN25, −US$ 26,23 FIXO). A F̄ = 10, c = 10 bps, a
  BT3E1 perde da BT3 em todas as células
  (−US$ 57,55 a −US$ 478,94): economiza ~US$ 3–6 por
  chamada adiada e paga um dia de desvio. Interpolando
  linearmente entre os dois F̄ (grosseiro), o ponto de
  equilíbrio da BT3E1 fica em F̄ ≈ US$ 14–32/chamada
  nesta escala de NAV (US$ 90.000) — abaixo disso,
  chama na hora; acima, espera.
- **O segundo dia de espera não paga.** BT3E2 fica
  abaixo da BT3E1 em NAV mediano em todas as células
  a F̄ = 50, c = 10 bps (−US$ 2,84 a −US$ 207,98),
  com os mesmos ~10 adiamentos e desvio um pouco
  maior: quase todo o ganho está no primeiro dia.
- **Mediana sobe, certeza nem sempre.** Na GEOM/LIN a
  F̄ = 50, c = 10 bps, a BT3E1 tem NAV mediano maior
  que a BT3 (+US$ 484,87) mas vence o L1 em menos
  caminhos (77,8% contra 84,7%): a espera troca
  custo certo por variância de desvio. E a captura
  passa de 100% contra o oráculo sem espera
  (103,7% GEOM/QUAD) — mede a régua, como na T106.

## Leitura

Keeper paciente é complemento barato da banda quando
o F condicional é alto em relação ao NAV: um dia de
espera com limiar 1,5×F̄ e teto de desvio de 20%
recupera a maior parte do imposto da T109 sem mexer
na largura da banda. Mas a decisão é de escala, igual
à da T106: o mesmo desenho que ganha ~US$ 900/trimestre
a F̄ = 50 perde ~US$ 100–480 a F̄ = 10, então o M4
precisa cotar o F condicional e compará-lo ao ponto de
equilíbrio (~US$ 14–32 nesta escala) antes de ligar a
espera. Espera de horas, não de um dia, deve pagar
mais que este proxy — o desvio carregado por horas é
menor. Nada disto decide a Fase 2; prepara a decisão
junto da T26, T36, T90–T109 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/c, a forma da
correlação (LIN/QUAD determinística em |r| do dia), o
limiar 1,5×, a espera máxima e o teto de 20% são
grade, não estimativa nem cotação de keeper/gas (M4)
— limiar e teto não foram varridos; a espera diária é
proxy pessimista da espera intradia (gas real cai em
horas, com componente próprio e defasagem, e o keeper
pode fatiar a chamada); funding fora do NAV; se a
chamada diária já acontece por outro motivo, o F
marginal é ~zero e esperar não economiza nada;
fronteira de liquidação com delta derivado durante a
espera não medida além do teto de 20%; ponto de
equilíbrio por interpolação linear entre dois F̄;
captura é razão de medianas contra oráculo sem espera;
medianas de 2.000 caminhos têm erro de amostragem e
diferenças abaixo de ~0,5% não são ranking; piso
zero, liquidação C1 não modelada além do zero do NAV.
