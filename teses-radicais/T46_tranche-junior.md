# Tese 46 — Tranche júnior de primeira perda: a primeira perda precisa ser do holder?

**Fonte:** `simulation/sim_t46_tranche_junior.py` +
`simulation/results_t46_tranche_junior.csv` (self-checks passam;
cenário 59 da simulação principal cruza os números). **Não é
decisão tomada.**

## A premissa questionada

O NAV do holder é a única margem do vault: semana de alta morde
o holder desde o primeiro dólar e a fronteira do pacote §10 é
+100% na semana. E se um capital externo júnior `J = b·S`
(`S` = NAV sênior do holder, US$ 90.000) entrar na margem desde
o início, absorvendo a primeira perda de cada semana até `J`,
enquanto o ganho vai inteiro ao sênior e o short continua com
nocional `S` (sênior −1x antes do buffer)? O sênior paga prêmio
anual sobre `J` (grades de 10% e 50%/ano, sem fonte — nenhum
provedor cotado, M4). Fronteira sênior: `r = 1 + b` (equity
total `S+J` sobre nocional `S`).

Difere da T25 (reserva interna retida dos ganhos do próprio
holder), da T33 (standby que injeta só no gatilho e compra DOWN
em distress) e da T23 (tranches de tempo, não de capital). Na
prática o júnior vende um put spread semanal sobre o BTC — a
T15 com outro nome jurídico. E se o júnior for o próprio
holder, não há tese: é desalavancagem (nocional `S` sobre
equity `S+J` = `L = 1/(1+b)`, Tese 7).

## Variantes e números (52 semanas, funding +5,6%/ano, settle 0,03%)

| caminho | pacote | júnior25 sem reposição | júnior25 com reposição | júnior50 com reposição | júnior25 prêmio50 |
|---|---:|---:|---:|---:|---:|
| Plano | US$ 93.708,98 | US$ 91.298,38 | US$ 91.298,38 | US$ 88.887,79 | US$ 78.934,73 |
| Volátil +10%/−9,09% | US$ 58.200,46 | US$ 74.561,27 | US$ 876.741,22 | US$ 855.986,44 | US$ 796.570,87 |
| Crash −10%×13 | US$ 323.097,62 | US$ 320.167,17 | US$ 315.115,95 | US$ 307.213,55 | US$ 279.105,69 |
| Alta lenta +2%×52 | US$ 32.812,03 | US$ 42.203,28 | US$ 91.396,52 | US$ 89.140,05 | US$ 82.693,48 |
| Alta +50%×2 | US$ 23.477,69 | US$ 35.213,64 | US$ 51.380,03 | US$ 88.907,48 | US$ 44.541,13 |
| Emboscada +10%/+90% | US$ 8.516,51 | US$ 23.502,64 | US$ 31.992,47 | US$ 53.348,59 | US$ 27.670,59 |
| Salto +100% | US$ 0,00 | US$ 23.453,32 | US$ 22.866,37 | US$ 44.454,00 | US$ 19.695,34 |
| Salto +125% | US$ 0,00 | US$ 0,00 | US$ 0,00 | US$ 22.232,13 | US$ 0,00 |
| Rebote −50%/+90% | US$ 14.187,39 | US$ 37.562,16 | US$ 47.979,17 | US$ 80.019,81 | US$ 41.524,27 |
| Reversão +50%/−33,3% | US$ 62.523,05 | US$ 93.652,82 | US$ 91.310,52 | US$ 118.539,89 | US$ 79.245,66 |

- **Sem reposição é seguro de evento único, e funciona como
  tal:** o salto de +100% deixa US$ 23.453,32 em vez de zero
  (fronteira +125%), a emboscada US$ 23.502,64 vs US$ 8.516,51,
  o volátil US$ 74.561,27 vs US$ 58.200,46 (buffer consumido
  nas primeiras altas; depois é o pacote partindo de base
  maior). Custo no plano/crash: prêmio de US$ 2.363,96 no ano
  (sênior US$ 91.298,38 vs US$ 93.708,98 no plano). O júnior
  perde os US$ 22.500,00 inteiros em quase todo caminho
  adverso e ganha US$ 2.363,96 no plano/crash — payoff
  binário, precificável só como opção (probabilidade do
  evento × perda), não como "10%/ano sobre o capital".
- **Com reposição a prêmio fixo não é produto, é arbitragem
  contra o júnior:** restaurar `J = 0,25·S` toda semana faz o
  júnior absorver US$ 859.815,87 no ano volátil (líquido
  −US$ 851.547,18) e US$ 94.310,36 na alta lenta, enquanto o
  sênior nunca perde numa semana de alta de 10% (perda de
  10% de `S` < buffer de 25% de `S`) e compõe até
  US$ 876.741,22. Nem prêmio de 50%/ano sobre `J` (12,5%/ano
  sobre `S`; plano cai a US$ 78.934,73) chega perto: o
  júnior ainda perde US$ 768.870,05 no volátil. Reposição só
  existe com prêmio reprecificado a cada semana — e aí é
  comprar o put spread da T15 no mercado, com o preço que o
  mercado der.
- **Buffer maior compra fronteira, não eficiência:** júnior50
  sobrevive ao salto de +125% com US$ 22.232,13 (fronteira
  +150%), mas no plano custa o dobro de prêmio (US$ 88.887,79)
  e no volátil com reposição continua sendo a mesma
  arbitragem (absorção da mesma ordem).

## Trade-off

A favor (sem reposição): fronteira +125% sem mudar a exposição
−1x nem o colateral, proteção exatamente no evento que zera o
pacote, custo conhecido no plano. Contra: exige um vendedor de
seguro que hoje não existe para este vault; o prêmio justo é
preço de opção (volatilidade implícita semanal do BTC), e a
grade de 10%/ano provavelmente subprecifica — o júnior racional
cobra mais ou exige participação no ganho, o que quebra o
"ganho inteiro do sênior". Com reposição, o desenho só fecha
com reprecificação semanal (T15). Há ainda substância jurídica:
tranche sênior/júnior pode virar valor mobiliário/seguro
regulado — não modelado.

## Recomendação registrada (sem decidir)

Não desenhar tranche com reposição a prêmio fixo (arquivar essa
forma). A forma sem reposição só entra se houver cotação real
de prêmio comparável ao put spread da T15 — cotar os dois
juntos no M4 e ficar com o mais barato, se algum. Decidir
junto com o pacote §10, a T15, a T25 e a T33: as quatro são
jeitos de pagar por proteção, e só um precisa existir.

## O que o responsável pelo projeto precisa decidir (Tese 46)

1. Proteção de primeira perda interessa como produto, ou a
   fronteira do pacote §10 (+100%/semana) basta?
2. Se interessa: sem reposição (evento único, prêmio como
   opção) cotado junto da T15 no M4, ou arquivar até existir
   provedor?
3. Reposição a prêmio fixo arquivada (arbitragem contra o
   júnior), restando só reprecificação semanal = T15?
4. Júnior com participação no ganho (quebra o −1x puro no
   crash) é aceitável se for o preço do provedor?

## Ressalvas honestas

Prêmios de 10%/50% ao ano sobre `J` são grades sem fonte (M4 —
nenhum provedor de primeira perda cotado; o preço justo é o do
put spread semanal). Caminhos à mão sem história real (M9 — a
frequência de semanas de alta decide o prêmio justo; aqui o
custo é condicional). Funding constante (M8) e vai inteiro ao
sênior; settle sobre o NAV sênior pós-absorção. Morte só no
fechamento semanal (fronteiras otimistas, pico intra-semana
fora). Mint/resgate com júnior depletado ou parcial não
desenhado (coortes compram buffer diferente pelo mesmo NAV —
T37). Substância jurídica de tranche/seguro não modelada.
