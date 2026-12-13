# Tese 87 — DOWN + strangle vendido: financiar o decay vende o crash

Data: 2026-12-13. Números de
`simulation/sim_t87_down_strangle_vendido.py` (self-checks
OK), cenário 100 cruza os mesmos números. Nada aplicado ao
contrato. Sem deploy, sem dinheiro real.

## A pergunta

A T85/T86 mediram COMPRAR volatilidade junto com o DOWN
(straddle ATM, strangle ±10%) e acharam combos direcionais
caros. A pergunta espelho é a que um detentor faria para
pagar o decay: VENDER o strangle da T86 (call US$ 99.000,
put US$ 81.000), receber o prêmio de US$ 4.904,97 na mesma
grade (σ = 3%/dia, 30 dias) e deixar o prêmio financiar o
decay do DOWN no lateral. Capital líquido US$ 85.095,03
(94,55% do nocional). O prêmio paga a conta?

## Os números

- **No lateral calmo paga; no lateral violento, não.** A
  ±2%/dia por 30 dias o decay do DOWN é US$ 1.053,03 e o
  prêmio é 4,66x isso: combo +US$ 3.851,94 contra
  −US$ 1.053,03 do DOWN sozinho. A ±10%/dia o decay é
  US$ 21.654,71 e o prêmio cobre só 22,65%: combo
  −US$ 16.749,75 contra −US$ 21.654,71. O financiamento
  funciona exatamente onde o decay já era pequeno.
- **O crash vira teto.** Em um dia, qualquer queda além de
  −10% rende os mesmos US$ 13.904,97 (15,45% do nocional):
  a put vendida come o ganho do DOWN dólar a dólar. Crash
  de −50%: +US$ 13.904,97 contra +US$ 45.000,00 do DOWN
  sozinho — o detentor entrega US$ 31.095,03 do evento que
  o token existe para capturar. Em tendência de queda
  (−2%/dia, 30 dias): +US$ 46.021,10 contra
  +US$ 73.022,54.
- **A alta perde o piso.** O DOWN sozinho perde no máximo
  o capital (piso zero do NAV); com a call vendida a perda
  não tem teto. Alta de +50% num dia: −US$ 76.095,03
  (patrimônio restante US$ 9.000,00, contra −US$ 45.000,00
  do DOWN sozinho); patrimônio zero a +55% num dia;
  +100%: −US$ 166.095,03, quase o dobro do capital
  líquido; +200%: −US$ 256.095,03. Em tendência de alta
  (+2%/dia, 30 dias): −US$ 100.023,99 contra
  −US$ 40.906,41 — perda maior que o capital líquido sem
  nenhum dia extremo. Na prática a margem liquida antes:
  o combo exige margem de opções vendidas e pode ser
  encerrado pela corretora no caminho, custo que a grade
  não modela.
- **A zona de lucro é larga e rasa.** Equilíbrio a +5,45%
  de alta num dia: qualquer queda, BTC parado
  (+US$ 4.904,97) ou alta até +5,45% lucra — mas o ganho
  máximo é o teto de US$ 13.904,97 e a perda é ilimitada.
  Prêmio anualizado bruto US$ 58.859,59/ano (65,40% do
  nocional, o mesmo número que a T86 pagava de rolagem),
  antes de qualquer payoff. Identidade de espelho:
  vendido (T87) + comprado (T86) = 2x o P&L do DOWN
  sozinho em qualquer caminho — vender volatilidade não
  cria retorno, só redistribui o do token entre teto e
  cauda.

## Leitura

Vender volatilidade sobre o DOWN é vender o próprio
produto: capa o crash em 15,45% do nocional, descapa a
perda de alta que o piso zero do NAV limitava, e o prêmio
só financia o decay onde ele já era pequeno (±2%/dia) —
no lateral que dói (±10%/dia) cobre 22,65%. Para o
projeto: (1) a família de opções (T81/T83/T84/T85/T86)
ganha o espelho — comprar volatilidade é direcional e
caro, vender é teto no crash com cauda ilimitada, nenhum
dos dois é "renda sobre o DOWN"; (2) material honesto
mostraria o teto de US$ 13.904,97 e o patrimônio zero a
+55% ao lado de qualquer prêmio anualizado; (3) quem quer
vender volatilidade vende o strangle sozinho, sem travar
94,55% do nocional num token cuja cauda ele acabou de
vender. Nada disto decide a Fase 2; prepara a decisão
junto da T15, T39, T69, T72, T73, T81, T82, T83, T84,
T85, T86 e do pacote §10.

## Ressalvas

Black-Scholes europeu r = 0 sem skew/smile nem spread
(com skew de queda a put real de US$ 81.000 rende mais e
a call de US$ 99.000 menos que a grade; nenhuma venue
cotada, M4), σ = 3%/dia é a grade da T81/T83/T84/T85/T86,
strikes fixos em ±10% sem varredura de distância. Opções
exercidas só no vencimento, sem margem, liquidação
intradiária, venda de valor temporal nem ajuste de delta —
a cauda real é cortada pela corretora antes do patrimônio
negativo, ao custo de encerrar a posição no pior momento;
prêmio anualizado com prêmio constante sobre o nocional
cheio. Caminhos à mão sem série real (M9); DOWN bruto de
custos internos, funding do vault, desconto T40/T62 e
impostos; payoff diário do desenho base, com piso zero do
NAV.
