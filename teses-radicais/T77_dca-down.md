# Tese 77 — DCA em DOWN: o aporte periódico não conserta o decay, só muda o relógio

Data: 2026-12-13. Números de
`simulation/sim_t77_dca_down.py` (self-checks OK),
cenário 90 cruza os mesmos números. Nada aplicado ao contrato.
Sem deploy, sem dinheiro real.

## A pergunta

Todas as teses de uso supuseram entrada de uma vez. O detentor
comum entraria com aportes periódicos (DCA): em BTC, o DCA é
vendido como antídoto de volatilidade — compra mais quando cai.
Funciona num ativo inverso com decay? Orçamento de US$ 90.000
em 30 dias: aporte único no dia 0, 3 aportes de US$ 30.000
(dias 0/10/20) ou 30 aportes diários de US$ 3.000, avaliados no
dia 30. Cada lote vale aporte × D₃₀/D_t, com D o índice do DOWN.

## Os números

- **Na tendência, o DCA é só exposição parcial.** Queda de
  −2%/dia por 30 dias: único US$ 163.022,54 (+81,14%), 3
  aportes US$ 135.489,10 (+50,54%), DCA diário US$ 124.138,32
  (+37,93%). Alta de +2%/dia: único US$ 49.093,59 (−45,45%),
  DCA US$ 66.813,81 (−25,76%). O DCA fica entre o caixa
  (US$ 90.000) e o aporte único porque a idade média do lote é
  15,5 dias contra 30, e a fração média do orçamento exposta é
  51,67% — no primeiro dia, só 3,33% do orçamento está dentro.
  Não há mágica de custo médio: há metade do relógio.
- **O momento do choque decide tudo.** Mesmo BTC final, mesmo
  orçamento: crash de −50% no dia 1 deixa o DCA em US$ 91.500
  (+1,67%) contra US$ 135.000 do aporte único — 29 dos 30
  aportes compram depois do crash, já a US$ 150. O mesmo crash
  no dia 30 paga os US$ 135.000 cheios aos dois. Espelho na
  alta: +50% no dia 1 deixa o DCA em US$ 88.500 (−1,67%)
  contra US$ 45.000 do único; no dia 30, os dois fecham em
  US$ 45.000. Quem faz DCA como hedge está desprotegido
  exatamente no começo, quando a posição ainda não existe —
  hedge se dimensiona pelo nocional (T69), não pelo calendário
  de aportes.
- **No lateral, a fase manda — e pode inverter o sinal.**
  Lateral ±10% com BTC parado: único US$ 68.345,29 (−24,06%),
  DCA US$ 82.287,91 (−8,57%). Mas invertendo a fase do ciclo
  (começa com queda do BTC), o mesmo DCA fecha em
  US$ 74.708,76 (−16,99%) — o aporte único nem percebe a fase.
  A ±2%: único US$ 88.946,97 (−1,17%), DCA US$ 90.349,98
  (+0,39%) numa fase e US$ 88.577,38 (−1,58%, pior que o
  único) na outra. O "comprar na baixa" do DCA em DOWN depende
  de o calendário de aportes cair depois dos dias de alta do
  BTC (DOWN barato) — é a fase da âncora da T61 aplicada ao
  comprador, não uma propriedade do produto.
- **Custo médio abaixo do inicial não é lucro.** No lateral
  ±10%, o DCA acumula 1.083,60 DOWN a custo médio de
  US$ 83,06, bem abaixo dos US$ 100 iniciais — e o preço final
  é US$ 75,94. Num ativo com deriva secular para baixo
  (decay, T72), comprar cada vez mais barato é acompanhar a
  queda, não vencê-la. O DCA em BTC se apoia na hipótese de
  deriva positiva do BTC; em DOWN, a deriva estrutural é
  −mu − σ² + 2f por dia (T72), e nenhum calendário de aportes
  muda o retorno esperado por lote — só a idade de cada um.
- **Funding premia quem entrou cedo.** Lateral ±2% com
  funding de +3 bps/dia: único US$ 90.562,98 (+0,63%), DCA
  US$ 91.193,20 (+1,33%) — aqui o DCA ganha do único, mas
  pela fase favorável do caminho, não pelo funding: lote novo
  coleta menos dias de funding que lote velho. Separar os dois
  efeitos na divulgação importa, senão o DCA vira propaganda
  com o sinal errado.
- **Custo fixo pune o aporte pequeno.** A taxa de mint de
  10 bps custa os mesmos US$ 90 no total, único ou fatiado.
  Mas um custo fixo de US$ 5 por aporte (grade) custa US$ 150
  no DCA de 30 aportes (0,17% do orçamento de US$ 90 mil) e
  os mesmos US$ 150 num DCA de US$ 9 mil no total — 1,67%,
  mais que um mês de decay a ±2%. Aporte diário pequeno é o
  formato que o custo fixo (T53/T63) mais penaliza; aporte
  semanal ou mensal dilui.

## Leitura

DCA em DOWN é diversificação de momento de entrada, não
antídoto de decay: metade da exposição média, resultado entre
caixa e aporte único na tendência, e no lateral um resultado
que depende da fase do calendário. Para o projeto: se houver
material de "aportes programados", ele precisa mostrar a
tabela honesta (crash cedo paga US$ 91.500, não US$ 135.000),
avisar que hedge não se acumula por calendário e sugerir
frequência que dilua o custo fixo. E o tamanho total continua
sendo decisão de Kelly (T73): o DCA só atrasa a chegada ao
tamanho escolhido, com 51,67% de exposição média no caminho.

## Ressalvas

Caminhos à mão sem série real (M9); a fase do ciclo é
construída, não medida — com retornos reais o efeito de fase
vira ruído, não some. Taxa de mint de 10 bps, custo fixo de
US$ 5 e funding constante de +3 bps/dia são grades sem fonte
(M4/M8). DOWN bruto além do funding onde dito: custos internos
do vault, desconto T40/T62, impostos e rendimento do caixa
ainda não aportado fora. Payoff diário −r do desenho base, sem
a fronteira intradiária do short. Nada disto decide a Fase 2;
prepara a decisão junto da T53, T61, T63, T69, T72, T73 e do
pacote §10.
