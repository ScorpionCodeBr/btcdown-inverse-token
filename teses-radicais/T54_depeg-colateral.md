# Tese 54 — Depeg do colateral × movimento do BTC: amplificação e corrida que troca de sinal

> Tese radical, 2026-12-12. Não é decisão tomada. Números de
> `simulation/sim_t54_depeg_colateral.py` (stdlib only, self-checks
> passam) e `results_t54_depeg_colateral.csv`; cenário 67 da
> simulação principal cruza os mesmos números. As grades de `d` são
> ilustrativas, sem fonte no repo — medir a base wBTC/BTC é M4/M9.

## A premissa questionada

`docs/RISKS.md` §6 registra que o wBTC pode descolar do BTC, e a
T45 precificou um desconto de 10% do wBTC com o BTC **parado**
(NAV US$ 90 mil → US$ 81 mil). Ninguém precificou a interação: o
short é sobre BTC de verdade, o colateral é o ativo embrulhado, e o
NAV publicado usa o oráculo BTC/USD — que não enxerga a razão
wBTC/BTC. Os dois feeds de BTC concordam, a divergência é zero e a
pausa de >1% (invariante) nunca dispara: é um impairment que o
desenho de oráculo atual é estruturalmente cego para ver.

Balanço na âncora (desenho do contrato, short 2x): colateral
1 wBTC, short de 2 BTC, `P0 = US$ 90.000`, NAV publicado
US$ 90.000.

```
NAV_pub(P)  = 180.000 − P
equity_real = (1−d)·P + 2·(P0−P) = NAV_pub − d·P
```

O shortfall é `d·P`: **encolhe no crash e cresce na alta**,
enquanto o NAV publicado faz o contrário. A fração de impairment
`d·P/NAV_pub` é amplificada exatamente quando o vault está mais
fraco. O equity zera em `P = 2·P0/(1+d)`, antes dos +100%
publicados.

## Números (d = 10% salvo indicação)

| Caso | NAV publicado | Equity real | Shortfall | Fronteira de morte |
|---|---:|---:|---:|---:|
| Sem depeg, parado | US$ 90.000 | US$ 90.000 | 0,00% | +100,00% |
| d=10%, parado | US$ 90.000 | US$ 81.000 | 10,00% | +81,82% |
| d=10%, BTC −50% | US$ 135.000 | US$ 130.500 | 3,33% | +81,82% |
| d=10%, BTC +50% | US$ 45.000 | US$ 31.500 | 30,00% | +81,82% |
| d=10%, BTC +90% | US$ 9.000 | −US$ 8.100 | 190,00% | +81,82% |
| d=1%, parado | US$ 90.000 | US$ 89.100 | 1,00% | +98,02% |
| d=5%, parado | US$ 90.000 | US$ 85.500 | 5,00% | +90,48% |
| d=25%, parado | US$ 90.000 | US$ 67.500 | 25,00% | +60,00% |
| USDC pacote d=10%, +50% | US$ 45.000 | US$ 36.000 | 20,00% | +90,00% |
| USDC pacote d=10%, −50% | US$ 135.000 | US$ 126.000 | 6,67% | +90,00% |

Fluxos (f = 10% do supply/NAV, d = 10%):

| Fluxo | Extração vs pro-rata real |
|---|---:|
| Resgate 10% com BTC +50% | **+US$ 900** (corrida paga) |
| Resgate 10% com BTC parado | US$ 0 |
| Resgate 10% com BTC −50% | **−US$ 900** (quem sai subsidia quem fica) |
| Mint 10% e venda ao preço publicado | +US$ 891 líquidos da taxa de 0,10% |
| Mint 10% com d=1% (limiar de pausa) | +US$ 81 líquidos |

## Leitura

1. **O número plano da T45 é o caso benigno.** Os mesmos 10% de
   desconto valem 3,33% do NAV publicado depois de um crash de
   −50% e 30,00% depois de uma alta de +50% — um fator 9 entre os
   dois estados, sem o depeg mudar. A +90% o NAV publicado ainda
   mostra US$ 9.000 positivos sobre equity real de −US$ 8.100: o
   vault já morreu e o número publicado não sabe. A fronteira de
   morte cai de +100% para +81,82% (d=10%), +90,48% (d=5%),
   +60,00% (d=25%) — mesma forma funcional da margem de manutenção
   da T51 (`2/(1+x)−1`), causa completamente diferente: as duas se
   compõem, não se substituem.
2. **A corrida troca de sinal com a direção do BTC.** O resgate é
   pago em unidades de wBTC à taxa publicada, então quem resgata
   leva um haircut efetivo de `d` — mas o impairment é
   `d·P/NAV_pub`. Resgatar a fração `f` extrai `f·d·(P−NAV_pub)`:
   positivo (corrida paga, +US$ 900) só se o BTC subiu desde a
   âncora, zero com BTC parado, negativo no crash (−US$ 900: quem
   sai subsidia quem fica, porque o haircut de 10% é maior que o
   impairment de 3,33%). É o oposto das corridas da T42/T49, onde
   sair cedo paga em qualquer estado: aqui o incentivo de corrida
   aparece justamente no estado em que o vault está mais fraco
   (alta + depeg) e some no estado forte (crash + depeg).
3. **O vazamento de mint é via preço publicado, não via resgate.**
   Depositar wBTC comprado a `(1−d)` credita o valor publicado
   cheio; vender o DOWN mintado ao preço publicado extrai `d` por
   dólar nominal (US$ 891 líquidos num fluxo de 10% do NAV a
   d=10%), pago pelo comprador do DOWN. Segurar até o repeg captura
   o mesmo `d` do vendedor do wBTC, não dos outros holders.
   Resgatar na hora não extrai nada (recebe o wBTC de volta). Ou
   seja: o depeg do colateral é um subsídio a quem entra barato e
   sai pelo preço publicado — e um imposto silencioso a quem
   compra DOWN no secundário sem olhar a base wBTC/BTC (liga com o
   desconto secundário da T40).
4. **O pacote §10 troca o perfil, não elimina.** Com colateral
   USDC e short 1x, a perda de depeg é `d·US$ 90.000` fixa em
   dólar, independente de `P`: aos mesmos 10%, o pacote perde
   US$ 9.000 no crash (pior que os US$ 4.500 do wBTC) e US$ 9.000
   na alta de +50% (melhor que os US$ 13.500 do wBTC), com
   fronteira de +90,00% contra +81,82%. Cruzamento em `P = P0`. O
   α da T45 interpola entre os dois perfis — mas a T45 comparou os
   perfis com BTC parado, onde eles são idênticos por construção;
   a escolha de α é, na verdade, uma escolha de em qual estado
   (crash ou alta) o impairment de depeg morde mais.
5. **A pausa atual não vê este risco; uma pausa de base veria.**
   Divergência entre feeds BTC/USD é zero durante um depeg de
   wBTC. Um feed da razão wBTC/BTC com pausa de **mint** acima de
   um limiar (espelhando o 1% do invariante) limitaria a extração
   de mint do fluxo de 10% a US$ 81 líquidos em vez de US$ 891 — e
   pausar só o mint não prende quem quer sair (o resgate na alta
   continua extraindo, mas é o lado que a T49 já mostrou ser o
   perigoso de pausar). Fundo de seguro em wBTC tem o mesmo depeg:
   a reserva encolhe junto com o colateral que ela deveria cobrir.

## Trade-off e recomendação (sem decidir)

A favor de tratar: é o único impairment que o oráculo atual não
consegue ver nem em princípio, e a conta é trivial. Contra código
novo: feed de base é uma dependência de oráculo a mais (com os
próprios modos de falha da T49), e `d` é grade sem fonte — a base
wBTC/BTC histórica pode nunca ter chegado perto de 10%, ou pode
chegar só junto com o estresse que também move o BTC (correlação
não modelada). Recomendação: medir a série wBTC/BTC (desvio máximo,
duração, correlação com movimento do BTC) no M4/M9 antes de
qualquer limiar; se houver pausa, que seja de mint por base
wBTC/BTC, declarada ao lado da pausa de divergência; declarar a
fronteira de morte como função de `d` (e do `mm` da T51) em vez do
+100% pelado; decidir junto com o pacote §10, a T40, a T42, a T45
e a T51. Nenhuma mudança de contrato nesta rodada.
