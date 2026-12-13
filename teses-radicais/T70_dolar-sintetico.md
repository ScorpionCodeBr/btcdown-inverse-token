# Tese 70 — BTC + DOWN 50/50 rebalanceado: um dólar sintético?

Data: 2026-12-13. Números de `simulation/sim_t70_dolar_sintetico.py`
(self-checks OK), cenário 83 cruza os mesmos números. Nada aplicado
ao contrato. Sem deploy, sem dinheiro real.

## A pergunta

A T39 rebalanceava só a perna DOWN contra 1 BTC fixo — hedge, que
exige buffer de caixa para recomprar após a alta. E se as **duas**
pernas negociarem? Capital dividido 50/50 entre BTC e DOWN,
rebalanceado de volta a 50/50 todo dia vendendo o vencedor e
comprando o perdedor. Como o DOWN rende −r no dia em que o BTC
rende +r, o retorno bruto diário é zero por construção:
(1+r)/2 + (1−r)/2 = 1. Isso é um caixa sintético sem emissor de
fiat — e quanto custa a estabilidade?

## Os números

- **Bruto, é exato até a fronteira.** US$ 90.000 (US$ 45.000 em
  cada perna): BTC −50%, +50%, +99% e até +100% num dia deixam a
  carteira em **US$ 90.000** exatos. A +150% ela vale
  **US$ 112.500** — o DOWN não vai negativo, então além da
  fronteira a carteira ganha; mas o vault morre, não há DOWN novo
  para o ajuste comprar, e no dia seguinte a carteira é só BTC
  descoberto. A estabilidade sobrevive ao dia da fronteira, o
  produto não.
- **O ajuste diário é pequeno e o arrasto também.** Ajuste =
  |r|/2 da carteira (a |r| = 2%, US$ 900/dia). Taxas de 10 bps nas
  duas pernas (mint/resgate do DOWN + spot BTC na grade) custam
  US$ 1,80/dia a |r| = 2% — arrasto de **0,72%/ano** (carteira
  US$ 89.351,76 em 365 dias). A |r| = 5%: 1,77%/ano
  (US$ 88.410,66). A |r| = 10%: 3,42%/ano (US$ 86.917,77).
- **Sem rebalancear, não é caixa.** 50/50 estático no lateral
  volátil de 10 dias (±10%, BTC de volta ao início): **US$
  86.055,17** (−4,38% — metade do decay do DOWN entra na
  carteira). Rebalanceado no mesmo caminho, líquido de taxas:
  US$ 89.914,13 (−0,10%). Em tendência o estático ganha dos dois
  lados (+10%/dia ×10 e −10%/dia ×10 dão os mesmos
  US$ 132.408,94) — é a convexidade da T39/T69, não estabilidade.
- **Quem decide o carry é o funding, não a taxa.** A perna DOWN
  carrega um short de 2x o seu NAV, ou seja 1x a carteira
  inteira: funding de +3 bps/dia (baseline dos cenários 12–13,
  short recebe) rende **+11,57%/ano** com BTC parado
  (US$ 100.413,16); −3 bps/dia custa −10,37%/ano
  (US$ 80.664,07); −10 bps/dia, −30,59%/ano (US$ 62.466,29). O
  funding de equilíbrio contra o arrasto de taxas a |r| = 2% é
  só **+0,20 bps/dia** — qualquer funding médio acima disso paga
  o rebalanceamento, e qualquer funding negativo relevante
  transforma o "caixa" em carry negativo de dois dígitos.
- **As duas pernas são o mesmo wrapper.** A perna BTC é wBTC e o
  lastro do DOWN é wBTC: depeg de 13% com BTC parado leva a
  carteira a **US$ 78.300** (−13,00%, a perda cheia, sem
  diversificação nenhuma); congelamento/perda total do wrapper
  zera as duas pernas juntas. O dólar sintético troca o risco do
  emissor fiat pelo risco concentrado do custodiante do wBTC
  (T54/T55) mais o risco da venue do short.

## Leitura

A matemática fecha: 50/50 rebalanceado diariamente é um caixa
bruto exato, e o custo mecânico é baixo (0,72%/ano a |r| = 2%).
Mas ele não é uma stablecoin — é uma **posição de carry**: o
retorno líquido é o funding do short menos taxas, com sinal
incerto e magnitude de dois dígitos ao ano nas grades dos
próprios cenários do projeto. Some-se que a estabilidade exige
disciplina diária de ajuste no preço da âncora (T61), morre como
produto no dia de +100% e concentra 100% do risco de wrapper.
Como uso documentado ("caixa sintético para quem já está em
BTC", com a tabela de funding publicada) é honesto; como
"stablecoin sem fiat" seria a mesma venda enganosa que a T39
recusou para o hedge parado.

## Ressalvas

Retorno da perna DOWN é −r bruto: custos internos do vault
(settlement do short, impacto) fora, só o funding entra no bloco
D como sensibilidade constante (funding real é correlacionado ao
caminho, M8). Taxa spot BTC de 10 bps é grade ilustrativa sem
fonte (medir é M4); ajuste executado exatamente no preço da
âncora, sem slippage nem desconto secundário (T40/T62); depeg
aplicado igual às duas pernas sem a amplificação da T54; sem
série real (M9); impostos do rebalanceamento diário fora.

## Decisões para o responsável pelo projeto

1. Documentar o uso caixa-sintético 50/50 com a tabela (bruto
   exato, arrasto 0,72%/ano a |r| = 2%, carry = funding), ou não
   mirar esse público?
2. Se documentar: a palavra "stablecoin/caixa" fica proibida sem
   a tabela de funding ao lado, dado o −10,37%/ano a −3 bps/dia?
3. Serviço de rebalanceamento automático (o mesmo da T39) entra
   no desenho, ou só a receita publicada?

Decidir junto com a T39, a T54/T55 e o pacote §10.
