# Tese 71 — Hedge cruzado: DOWN protegendo altcoin (basis risk)

Data: 2026-12-13. Números de `simulation/sim_t71_hedge_cruzado.py`
(self-checks OK), cenário 84 cruza os mesmos números. Nada aplicado
ao contrato. Sem deploy, sem dinheiro real.

## A pergunta

A T39/T69 protegiam exposição em BTC — o ativo que o DOWN inverte
exatamente. Mas o usuário típico de cripto segura ETH ou outra
altcoin. Serve o DOWN como hedge dela? Modelo de um fator, grade
ilustrativa sem fonte (medir beta e correlação reais é trabalho de
dados, M9 — não desta simulação):

    r_alt = beta · r_btc + eps     (eps = choque idiossincrático)
    r_down = −r_btc                (bruto, dentro do dia)

Carteira: US$ 90.000 em altcoin + h · US$ 90.000 em DOWN. Como o
DOWN não tem margem, o capital total é 90.000 · (1 + h) — é sobre
ele que o retorno honesto se mede. Grade: beta = 1,2.

## Os números

- **A razão de hedge é o beta, e ela imobiliza mais que a
  posição.** Zerar a exposição ao fator BTC pede h = beta: a
  beta 1,2 são **US$ 108.000 de DOWN para proteger US$ 90.000 de
  altcoin — capital total US$ 198.000** (beta 0,8: US$ 162.000;
  beta 1,5: US$ 225.000). No crash limpo (BTC −50%, eps = 0) a
  carteira fica em US$ 198.000 exatos — proteção perfeita do
  fator, retorno zero sobre 2,2x o capital em risco aparente.
- **O hedge remove só a fração sistemática da variância.** Com
  sigma_btc = sigma_eps = 2%/dia e beta 1,2: vol diária cai de
  3,12% para 2,00% — **59,02% da variância some, 40,98% fica**
  (correlação implícita 0,7682). Se o choque próprio for maior
  (sigma_eps = 3%), só 39,02% da variância é removível; se for
  menor (1%), 85,21%. O DOWN protege o mercado, não o ativo.
- **O eps atravessa inteiro, inclusive no pior dia.** BTC −50%
  com eps −10%: carteira US$ 189.000 (−4,55% do capital total;
  sem hedge a alt sozinha cairia 70%, para US$ 27.000). Alt
  desabando sozinha (BTC parado, eps −30%): US$ 171.000
  (−13,64%) — o DOWN não paga nada. BTC +50% com eps −30% (alt
  sobe só 30%): também US$ 171.000 — a perna DOWN perde
  US$ 54.000 contra ganho de US$ 27.000 da alt. E na fronteira
  BTC +100% o DOWN zera e o vault morre: a carteira fecha o dia
  em US$ 198.000, mas sem hedge para o dia seguinte.
- **Carregar o hedge num lateral volátil sangra pelo decay
  multiplicado.** Lateral ±10% por 10 dias (eps = 0): carteira
  **US$ 187.554,87 (−5,28% do capital total em 10 dias)** — a
  perna DOWN decai para US$ 98.532,41 (fator 0,9123, o decay do
  cenário 3) e até a perna alt perde um pouco (US$ 89.022,46,
  porque beta amplifica a ida e a volta assimetricamente). O
  funding que empataria esse lateral é **+48,36 bps/dia** —
  uma ordem de grandeza acima de qualquer grade do projeto
  (+3 bps/dia é o baseline otimista). Taxas de montar/desmontar
  são o menor dos custos: US$ 216 ida e volta (10,91 bps do
  capital total).
- **Erro de beta vira exposição líquida direta.** h = 1,2 fixo e
  beta real 0,8: no BTC −50% a carteira *ganha* para US$ 216.000
  (sobre-hedge, exposição líquida −0,4); beta real 1,6: cai para
  US$ 180.000 (+0,4 descoberto). Se o beta saltar para 1,8 no
  crash — correlação tendendo a 1 na cauda, o padrão empírico
  usual em crises — a carteira fecha em US$ 171.000 (−13,64%)
  justamente no dia para o qual o hedge foi comprado.

## Leitura

O hedge cruzado funciona como matemática de fator e falha como
promessa simples: ele exige 1,2x o capital da posição em DOWN
(2,2x no total), remove só ~59% da variância na grade central,
deixa o choque próprio passar inteiro, sangra 5,28% em 10 dias
de lateral volátil e depende de um beta que tende a saltar na
cauda. Como uso documentado — "hedge do fator BTC para quem tem
altcoin, com a tabela de basis risk e o capital total declarado"
— é honesto e talvez seja o maior mercado endereçável do DOWN.
Como "proteja seu ETH" sem a tabela, é a mesma venda enganosa
que a T39/T70 recusaram. Um produto irmão −1x ETH resolveria o
basis, mas multiplica vault, venue e liquidez por ativo (decidir
com a T41, cesta multiativo).

## Ressalvas

Beta, sigma_btc e sigma_eps são grades ilustrativas sem fonte —
beta real varia por ativo, janela e regime, e eps correlacionado
com o crash (cauda) piora todos os números de cauda acima.
Retorno do DOWN é −r bruto: custos internos do vault, funding
(só entra como equilíbrio no bloco D), desconto secundário
T40/T62 e slippage fora. Rebalanceamento do h conforme o beta
muda não modelado (cada ajuste paga taxa e realiza decay).
Impostos fora. Sem série real (M9): nada aqui é medição de
mercado.
