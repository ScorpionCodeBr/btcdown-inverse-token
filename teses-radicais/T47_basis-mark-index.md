# Tese 47 — Basis mark/index: o NAV é marcado em qual preço?

**Fonte:** `simulation/sim_t47_basis_mark.py` +
`simulation/results_t47_basis_mark.csv` (self-checks passam;
cenário 60 da simulação principal cruza os números). **Não é
decisão tomada.**

## A premissa questionada

Existe um preço só. No pacote §10 (USDC + short 1x em perp), o
PnL e a liquidação da venue são marcados no **mark price** da
perp, mas mint/resgate e o NAV publicado seguem o **spot do
oráculo** (index). A divergência entre os dois — o basis
`b = mark/index − 1` — nunca ganhou número no repo: o M5
registrou que "a regra de reconciliação entre o mark price da
perp e o spot do oráculo não tem número" e que, sem ela, a
divergência "é uma opção gratuita para quem cunha ou resgata
contra o mais barato"; a T34 deixou "basis oráculo/venue fora
do modelo". Esta tese quantifica a lacuna.

Mecânica: semana com retorno do index `r`, basis inicial `b0`
(carreado da semana anterior) e basis final `b1`; o retorno do
mark é `r_mark = (1+r)·(1+b1)/(1+b0) − 1` e o PnL do short é
`−r_mark·S`. Variantes: **pacote** (`b = 0`), **basis fixo
+2%** (nível constante), **beta+10** (`b1 = +0,10·r`, o mark
exagera o movimento), **beta−10** (`b1 = −0,10·r`, o mark
amortece) e **alarga 2pp** (`b` salta de 0 para +2% na semana
1 e fica). Grades ilustrativas sem fonte — nenhuma série
mark/index foi medida (M4/M9).

## Variantes e números (52 semanas, funding +5,6%/ano, settle 0,03%)

| caminho | pacote | basis fixo +2% | beta+10 | beta−10 | alarga 2pp sem.1 | gap sem.1 (beta+10) |
|---|---:|---:|---:|---:|---:|---:|
| Plano | US$ 93.708,98 | US$ 93.708,98 | US$ 93.708,98 | US$ 93.708,98 | US$ 91.836,81 | US$ 0,00 |
| Volátil +10%/−9,09% | US$ 58.200,46 | US$ 58.200,46 | US$ 47.586,81 | US$ 68.446,90 | US$ 56.779,48 | US$ 990,00 |
| Crash −10%×13 | US$ 323.097,62 | US$ 323.097,62 | US$ 322.451,82 | US$ 323.626,11 | US$ 317.815,75 | −US$ 810,00 |
| Alta lenta +2%×52 | US$ 32.812,03 | US$ 32.812,03 | US$ 32.743,80 | US$ 32.880,26 | US$ 32.129,75 | US$ 183,60 |
| Alta +50%×2 | US$ 23.477,69 | US$ 23.477,69 | US$ 20.913,23 | US$ 25.572,68 | US$ 22.072,06 | US$ 6.750,00 |
| Emboscada +10%/+90% | US$ 8.516,51 | US$ 8.516,51 | US$ 0,00 | US$ 19.569,57 | US$ 8.308,57 | US$ 990,00 |
| Salto +100% | US$ 0,00 | US$ 0,00 | US$ 0,00 | US$ 16.733,33 | US$ 0,00 | US$ 18.000,00 |
| Salto +85% | US$ 14.142,06 | US$ 14.142,06 | US$ 0,00 | US$ 26.183,66 | US$ 10.678,56 | US$ 14.152,50 |
| Rebote −50%/+90% | US$ 14.187,39 | US$ 14.187,39 | US$ 0,00 | US$ 44.084,46 | US$ 14.092,87 | −US$ 2.250,00 |
| Reversão +50%/−33,3% | US$ 62.523,05 | US$ 62.523,05 | US$ 53.368,86 | US$ 70.945,95 | US$ 58.779,73 | US$ 6.750,00 |

- **O nível do basis não importa; a variação importa.** Basis
  fixo de +2% reproduz o pacote ao centavo em todos os
  caminhos (identidade no self-check): o short abre e fecha no
  mesmo basis deslocado. O risco é `Δb` dentro da época — o
  alargamento único de 2pp custa US$ 1.872,17 no plano
  (US$ 91.836,81 vs US$ 93.708,98), uma vez, não por semana.
  Quem vigia "o basis está em 2%" vigia a variável errada;
  quem vigia `Δb` semanal vigia a certa.
- **A fronteira de liquidação é no mark, não no oráculo.**
  Com beta+10, a fronteira no index cai de +100% para
  **+84,43%** (`(1+r)(1+0,10r) = 2`): o salto de +85% deixa
  US$ 14.142,06 no pacote e **zero** no beta+10. Pior: a
  emboscada (+10%/+90%) e o rebote (−50%/+90%), que o pacote
  sobrevive com US$ 8.516,51 e US$ 14.187,39, zeram no
  beta+10 — a segunda perna de alta parte com o basis já
  deslocado e estoura a fronteira do mark antes da do index.
  Com beta−10 a fronteira sobe para +129,84% e até o salto de
  +100% sobrevive com US$ 16.733,33. O sinal do beta decide
  se a fronteira publicada (+100%) é otimista ou pessimista —
  e hoje ninguém mediu esse sinal na venue do pacote.
- **O gap oráculo/venue é a opção gratuita do M5, com
  número.** Na semana de alta de +50% com beta+10, o oráculo
  publica NAV de US$ 45.000 e a equity na venue é US$ 38.250
  (gap de US$ 6.750, 7,5% do NAV, antes de settle/funding):
  quem resgata pelo NAV publicado sai com US$ 6.750 que a
  venue não tem, e quem fica paga. No crash o gap inverte
  (−US$ 810,00 na semana 1): resgatar pelo oráculo é vender
  barato. Sem regra de reconciliação (marcar o NAV pelo mark,
  ou pausar mint/resgate acima de uma tolerância de `|Δb|`),
  o fluxo informado arbitra o vault nos dois sentidos.
- **Ganho de basis no crash é empréstimo.** No crash
  −10%×13 o beta+10 termina em US$ 322.451,82, **abaixo** do
  pacote (US$ 323.097,62): o ganho da semana 1 volta na
  normalização do basis nas semanas planas seguintes. Só
  fechar/resgatar com o basis deslocado trava o ganho — o que
  liga esta tese à T42 (resgate sob impairment não
  reconhecido) e à T30 (quem paga o custo do fluxo).

## Trade-off

A favor de tratar: é lacuna registrada do próprio desenho
(M5, pergunta 4 da Tese 1), não invenção; a correção barata é
declarativa — publicar a fronteira como "no mark da venue" e
marcar o NAV de mint/resgate pela equity da venue (ou pausar
acima de tolerância de `Δb`), sem mudar exposição nem
colateral. Contra: marcar pelo mark importa o ruído da venue
para o preço do token (wick do mark vira wick do DOWN — a
T34 ao contrário) e exige feed do mark no contrato/keeper;
pausar mint/resgate por `Δb` quebra a promessa de liquidez
justo no estresse (T40). E o beta real pode ser ~0 em venue
profunda com funding que ancora o mark ao index — nesse caso
tudo acima é grade de estresse, não previsão. Só a medição
decide (M4/M9).

## Recomendação registrada (sem decidir)

Não prometer fronteira "+100%" sem o qualificador "no mark da
venue" e não publicar NAV de mint/resgate sem regra de
reconciliação: medir a série semanal de `Δb` e o beta
mark/index na venue candidata (M4/M9, junto da série real do
M9) antes de fixar tolerância; se o beta medido for
materialmente positivo, a fronteira honesta do pacote é a do
mark (+84,43% na grade beta+10), não a do oráculo. Decidir
junto com o pacote §10, a Tese 1 (pergunta 4), a T34 e a T42.

## O que o responsável pelo projeto precisa decidir (Tese 47)

1. NAV de mint/resgate marcado pela equity/mark da venue, ou
   pelo oráculo com pausa acima de tolerância de `|Δb|` — e
   qual tolerância?
2. A fronteira publicada passa a ser "no mark da venue"
   (com o número medido no M4), ou o +100% do oráculo segue
   como manchete com ressalva?
3. Medir `Δb`/beta mark/index entra no escopo do M4/M9
   (série real), ou a grade beta±10 basta como estresse?
4. Se o beta medido for positivo e grande: reduzir o short
   (Tese 7) para restaurar a fronteira, ou aceitar a
   fronteira do mark como desenho?

## Ressalvas honestas

Beta de ±10% e alargamento de 2pp são grades sem fonte
(M4/M9 — nenhuma série mark/index medida; venue profunda pode
ter beta ~0). Funding constante grade (M8): na venue real o
funding nasce do premium mark/index, então basis que alarga
paga funding maior ao short e compensa parte da perda — fora
do modelo, e a compensação real pode mudar o sinal líquido.
Morte só no fechamento semanal (fronteiras otimistas; wick
intra-semana do mark fora). Mark price real da venue pode ser
mediana/TWAP de index+premium, o que amortece o beta — a
fórmula exata é da venue escolhida (M4). Mint/resgate
intra-época contra o gap não simulado como fluxo (só o gap da
semana 1 é medido). Caminhos à mão sem história real (M9).
