# Tese 81 — DOWN vs put comprada: o hedge de perda limitada

Data: 2026-12-13. Números de
`simulation/sim_t81_down_vs_put.py` (self-checks OK),
cenário 94 cruza os mesmos números. Nada aplicado ao contrato.
Sem deploy, sem dinheiro real.

## A pergunta

A T15 mediu puts como mecanismo do vault; nenhuma tese mediu a
escolha do detentor entre comprar DOWN e comprar uma put de BTC
de 30 dias com strike no preço (ATM) sobre o mesmo nocional de
US$ 90.000. Os dois são vendidos como "proteção contra queda",
mas o preço da assimetria é cobrado de formas opostas: a put
cobra prêmio à vista e perde no máximo o prêmio; o DOWN não
cobra prêmio, mas perde sem teto na alta e sangra decay no
lateral. Prêmio por Black-Scholes (r = 0, sem skew), σ diário
de 2%/3%/5% como grades ilustrativas.

## Os números

- **O prêmio é o preço do teto de perda.** Put ATM de 30 dias:
  US$ 3.931,21 a σ = 2%/dia (4,37% do nocional), US$ 5.893,13
  a 3%/dia (6,55%), US$ 9.802,29 a 5%/dia (10,89%). É esse
  valor — e só ele — que o comprador da put pode perder.
- **No crash de um dia, o DOWN paga mais.** BTC −50% e parado
  até o vencimento: a put recebe US$ 45.000,00 de intrínseco,
  ganho líquido de US$ 39.106,87 depois do prêmio (σ = 3%);
  o DOWN vale US$ 135.000,00, ganho de US$ 45.000,00. A
  diferença é exatamente o prêmio: sem prêmio à vista, o
  hedge linear entrega o intrínseco cheio no evento.
- **Na alta, a conta inverte — e muito.** BTC +50% num dia: a
  put perde os US$ 5.893,13 do prêmio (6,55% do nocional); o
  DOWN cai para US$ 45.000,00, perda de US$ 45.000,00 — 7,64x
  o prêmio. O DOWN é hedge simétrico: protege a queda
  cobrando a alta inteira; a put é seguro: cobra o prêmio e
  devolve a alta.
- **Em tendência de queda, o reset compõe a favor.** BTC
  −2%/dia por 30 dias (US$ 90.000 → US$ 49.093,59): o DOWN
  vale US$ 163.022,54 (ganho de US$ 73.022,54), contra
  US$ 40.906,41 de intrínseco da put (US$ 35.013,28 líquidos).
  O payoff da put é linear no preço final; o do DOWN é
  exponencial no caminho — em queda persistente ele paga
  quase o dobro, porque cada dia de queda incide sobre um
  DOWN maior.
- **No lateral, os dois sangram — por relógios diferentes.**
  BTC parado em 30 dias: a put vence zero e perde o prêmio
  de US$ 5.893,13; o DOWN perde US$ 21.654,71 no lateral de
  ±10%/dia (−24,06%) e US$ 1.053,03 no de ±2%/dia (−1,17%).
  Theta da put é fixo no contrato; decay do DOWN é σ²
  realizado (T72) — o DOWN só é o hedge barato se a
  volatilidade realizada ficar abaixo da implícita no prêmio.
- **Carregar o hedge: rolar put é mais caro que o decay na
  grade.** Rolar a put ATM de 30 dias o ano inteiro a
  σ = 3%/dia custa US$ 71.699,76 (79,67% do nocional/ano,
  prêmio re-precificado ATM a cada rolagem); o arrasto do
  DOWN a σ = 3%/dia é US$ 25.199,74 (28,00%/ano, T72, sem
  funding). Um prêmio de 30 dias equivale a 75,25 dias de
  decay — quem segura DOWN por menos que isso, na grade,
  pagou menos pelo hedge que o comprador da put; quem segura
  sem prazo paga o decay para sempre, sem vencimento que o
  obrigue a re-decidir.

## Leitura

DOWN e put não são o mesmo produto com preços diferentes: a
put é seguro (perda limitada ao prêmio, alta preservada,
vencimento que força re-decisão); o DOWN é posição simétrica
com payoff exponencial no caminho (paga mais no crash e na
tendência, cobra a alta inteira e o decay realizado). Para o
projeto: (1) material de hedge (T39/T69/T74) deve mostrar a
put ao lado — o detentor que quer teto de perda não é cliente
do DOWN, e fingir que é gera o cliente errado; (2) o cliente
do DOWN é quem quer o payoff composto da tendência ou não tem
acesso a opções — é esse o argumento honesto; (3) a régua de
comparação publicável é prêmio implícito vs σ² realizado:
abaixo de ~75 dias na grade σ = 3%, o DOWN foi o hedge mais
barato; acima, a put rolada só perde se a vol realizada
confirmar a implícita. Nada disto decide a Fase 2; prepara a
decisão junto da T15, T39, T69, T72, T73 e do pacote §10.

## Ressalvas

Black-Scholes europeu, r = 0, sem skew/smile nem spread — put
real de BTC tem skew de queda e prêmio maior que o da grade
(M4: nenhuma venue cotada). σ de 2%/3%/5%/dia são grades sem
fonte; caminhos à mão sem série real (M9). Rolagem da put
assume prêmio ATM constante sobre o nocional cheio, sem
ajuste de strike por caminho. DOWN bruto além da taxa onde
dita (funding, custos internos, desconto T40/T62 e impostos
fora); payoff diário do desenho base.
