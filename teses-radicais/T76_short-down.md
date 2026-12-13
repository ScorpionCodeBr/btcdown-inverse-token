# Tese 76 — Short de DOWN: o long alavancado que coleta o decay

Data: 2026-12-13. Números de
`simulation/sim_t76_short_down.py` (self-checks OK),
cenário 89 cruza os mesmos números. Nada aplicado ao contrato.
Sem deploy, sem dinheiro real.

## A pergunta

Todas as teses de uso trataram o DOWN do lado long: hedge
(T39/T69/T71), colateral em loop (T68), reserva (T74), CDP
(T75). Ninguém mediu o lado oposto: **tomar DOWN emprestado,
vender e comprar BTC com o produto**. Se algum protocolo de
empréstimo listar o DOWN, o short dele nasce junto — e ele é
um produto em si: long alavancado de BTC sem perp, financiado
pelo decay que o long paga (T72).

Setup: capital E0 = US$ 90.000, empréstimo de b·E0 em DOWN,
ativo de (1+b)·E0 em BTC. O delta inicial é 1+2b: b = 0,5 dá
+2x (empresta US$ 45.000 de DOWN, segura US$ 135.000 de BTC);
b = 1 dá +3x. Sem rebalanceamento da posição, o patrimônio é
E/E0 = (1+b)·F − b·D, com F o fator acumulado do BTC e D o do
DOWN. Comparação: token alavancado +2x com reset diário.

## Os números

- **Num dia, é alavancagem exata.** BTC +50% leva o +2x a
  US$ 180.000 (+100%) e o +3x a US$ 225.000 (+150%). A morte
  num dia é o espelho da fronteira do vault: −50% zera o +2x
  (BTC a US$ 45.000), −33,33% zera o +3x (US$ 60.000).
- **Na alta, autodesalavanca.** +10%/dia × 10: o +2x estático
  fecha em US$ 334.464,70 (+271,63%), mas o token +2x com
  reset diário fecha em US$ 557.256,28 (+519,17%) — o reset
  recompra alavancagem todo dia, o short estático não. A
  alavancagem efetiva do estático cai de 2,00x para 1,09x
  (passivo encolhido a US$ 15.690,53). Quem compra "long 2x"
  via short de DOWN e segura recebe, na tendência, um long
  que vira 1x sozinho.
- **Na queda, a alavancagem sobe até liquidar.** −10%/dia:
  com LT de 75% sobre o ativo (grade), a liquidação chega em
  4,04 dias (BTC −34,67% acumulado) e o patrimônio zeraria em
  5,47 dias (−43,83%) — antes dos −50% do dia único, porque o
  passivo compõe a favor do DOWN. Num dia só, o LT de 75%
  liquida a −38,46%, com patrimônio ainda de US$ 20.769,23.
  O token com reset, no mesmo caminho de 10 dias, não morre:
  fecha em US$ 9.663,68 (−89,26%). Estático e reset são
  produtos opostos na cauda: um tem fronteira dura e coleta
  decay, o outro não tem fronteira e sangra.
- **No lateral volátil, o short coleta o decay.** BTC termina
  igual em 30 dias e o +2x estático **ganha**: US$ 100.827,36
  (+12,03%) a ±10%/dia, US$ 93.109,32 (+3,45%) a ±5%,
  US$ 90.526,52 (+0,59%) a ±2% — metade do decay do DOWN
  (b = 0,5) cai no patrimônio. O token +2x com reset perde
  exatamente o que o DOWN perde no mesmo ciclo
  (US$ 68.345,29 / US$ 83.781,36 / US$ 88.946,97 — identidade
  algébrica do ciclo de 2 dias). É a T72 com sinal trocado:
  long de DOWN vende variância, short de DOWN compra o
  prêmio dela sem pagar opção.
- **A taxa de empréstimo de equilíbrio é σ² − 2f.** Pela T72,
  o passivo derrete a σ² − 2f por dia (mu = 0): o short pode
  pagar até 4,00 bps/dia (14,60%/ano simples) a σ = 2%/dia
  sem funding, 9,00 bps/dia (32,85%/ano) a σ = 3%. Com
  funding de +3 bps/dia, o equilíbrio cai para −2,00 bps/dia
  a σ = 2% — negativo: o funding que o long recebe já paga o
  decay, e nenhum borrow positivo fecha a conta do short; a
  σ = 3% restam 3,00 bps/dia (10,95%/ano). Ou seja: mercado
  de empréstimo de DOWN só existe com borrow alto quando a
  volatilidade supera o funding — e o emprestador, recebendo
  o borrow de equilíbrio, fica com o retorno do DOWN mais
  σ² − 2f, isto é, aproximadamente −mu: emprestar DOWN no
  equilíbrio é abrir mão do decay inteiro.
- **O squeeze é limitado pelo mint elástico.** Recomprar o
  passivo de US$ 45.000 com prêmio secundário de 10% custa
  US$ 4.500 (5,00% do capital); mintar DOWN novo para
  devolver custa a taxa de mint — US$ 45 a 10 bps (0,05%).
  Diferente de uma ação hard-to-borrow, o supply elástico põe
  teto no squeeze enquanto o mint estiver aberto; com mint
  pausado (oráculo, fronteira), o teto some e o prêmio
  secundário (T40/T62) vira o preço da saída do short —
  exatamente no estresse em que ele mais precisa sair.

## Leitura

O short de DOWN é o produto-espelho que um mercado de
empréstimo criaria sem pedir licença: long alavancado que
coleta decay, autodesalavanca na alta e tem fronteira dura
na queda. Para o projeto, as decisões são de divulgação e de
parâmetro, não de contrato: publicar a taxa de borrow de
equilíbrio σ² − 2f ao lado do sigma de equilíbrio da T72
(quem empresta ou toma emprestado lê o mesmo número), avisar
que "2x estático ≠ 2x com reset" (a alavancagem efetiva
deriva para 1,09x na alta e para a liquidação na queda), e
decidir se o mint aberto durante estresse é também uma
proteção ao short (teto de squeeze) ou se a pausa do mint
deve considerar o passivo de shorts que ela estrangula.
Apoiar listagem em mercado de empréstimo (T75) implica
aceitar este short — as duas decisões são a mesma.

## Ressalvas

LT de 75%, taxa de mint de 10 bps e prêmio de 10% são grades
ilustrativas sem fonte (medir é M4); protocolos reais têm
liquidação parcial, bônus e oráculo próprios, e o borrow
real flutua com utilização. A fórmula de equilíbrio usa a
aproximação da T72 (mu = 0, funding constante; real é M8) e
DOWN bruto além do funding: custos internos do vault,
desconto T40/T62 na recompra forçada e impostos fora.
Payoff diário −r do desenho base, sem a fronteira
intradiária do short do vault. Sem série real (M9). Nada
disto decide a Fase 2; prepara a decisão junto da T40, T62,
T68, T72, T75 e do pacote §10.
