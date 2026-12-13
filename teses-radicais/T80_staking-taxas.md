# Tese 80 — Staking das taxas: rendimento ou reciclagem?

Data: 2026-12-13. Números de
`simulation/sim_t80_staking_taxas.py` (self-checks OK),
cenário 93 cruza os mesmos números. Nada aplicado ao contrato.
Sem deploy, sem dinheiro real.

## A pergunta

Nenhuma tese mediu distribuir as taxas de fluxo do desenho
(0,05%–0,1% por mint/resgate) a quem trava DOWN — o
"staking com rendimento" que produtos vizinhos anunciam. A
conta é fluxo contra estoque: rendimento diário por dólar
travado = taxa × turnover ÷ fração travada, onde turnover =
volume diário de mint+resgate ÷ NAV. NAV de referência
US$ 90.000.

## Os números

- **Com todos travados, o rendimento honesto é pequeno.**
  Taxa de 10 bps: turnover de 1%/dia rende 0,37%/ano; 5%/dia
  rende 1,84%/ano; 10%/dia rende 3,72%/ano. Só a 40%/dia de
  turnover o rendimento (15,72%/ano composto) alcança a ordem
  do arrasto de variância da T72.
- **Pagar o decay com taxa exige girar o vault inteiro.**
  Equilíbrio contra o arrasto σ²/dia (T72, mu = 0, sem
  funding): σ = 2%/dia e taxa de 10 bps pedem turnover de
  40%/dia (US$ 36.000/dia sobre o NAV de referência,
  146x o NAV em volume por ano); taxa de 5 bps, 80%/dia;
  σ = 3%/dia, 90%/dia; σ = 5%/dia, 250%/dia — mais que o
  dobro do NAV girando todo dia. Funding positivo (T72)
  alivia a conta, mas então quem paga é o funding, não a
  taxa, e ele já entra no NAV de todos.
- **APY alto de staking é denominador pequeno.** Com turnover
  de 5%/dia e taxa de 10 bps, travar só 50% do supply mostra
  3,72%/ano; 25%, 7,57%/ano; 10%, 20,02%/ano — sem um dólar
  a mais de receita: os 90% não travados pagam a taxa na
  entrada e na saída e não recebem nada. O APY anunciado
  mede a fração travada, não a saúde do produto; e ele cai
  exatamente quando o anúncio funciona e mais gente trava.
- **É reciclagem dentro da base de detentores.** Quem entra e
  sai paga o round-trip de 20 bps (taxa de 10 bps); ao
  rendimento de turnover 5%/dia, são 40 dias travado só para
  recuperar a própria taxa — igual a 5 bps (40 dias), porque
  custo e rendimento escalam juntos. Não há fonte externa:
  o "rendimento" é transferência do fluxo (detentores
  presentes e futuros) para o estoque travado.
- **A trava cobra na cauda.** No rendimento de equilíbrio
  (σ = 2%/dia, 4 bps/dia), pagar a perda de um único dia de
  BTC +50% sem poder sair (−50% do travado) leva 1.732,87
  dias de rendimento; um dia de +90% (−90%), 5.756,46 dias.
  Staking de um ativo cuja cauda é o dia de +100% troca a
  única defesa do detentor (sair, T78) por bps.
- **Desviar a taxa desfinancia o resto.** A turnover de
  5%/dia e 10 bps, a receita é US$ 4,50/dia sobre o NAV de
  referência — 28,57 semanas para somar 1% do NAV. É essa
  receita que financiaria fundo de seguro, keeper (T53/T65)
  e custos fixos; pagá-la ao staking é escolher anúncio em
  vez de reserva.

## Leitura

Staking das taxas não cria rendimento: recicla a taxa do
fluxo para o estoque, com APY inversamente proporcional à
fração travada, e exige turnover de dezenas a centenas de
por cento do NAV por dia para compensar o decay. Para o
projeto: (1) não anunciar APY de staking sem o turnover e a
fração travada ao lado; (2) a taxa de fluxo tem destino
melhor no fundo de seguro/keeper, onde ela compra
sobrevivência, não marketing; (3) se houver trava, ela
precisa de saída de emergência precificada, porque a cauda
do DOWN é exatamente quando sair importa. Nada disto decide
a Fase 2; prepara a decisão junto da T22, T30, T53, T65,
T72 e do pacote §10.

## Ressalvas

Turnovers de 1%/5%/10%/dia e frações travadas são grades
ilustrativas sem fonte (M4); taxas de 5/10 bps são as pontas
do invariante do desenho. Arrasto σ²/dia é a aproximação da
T72 (mu = 0, sem funding — funding real é M8, série real é
M9). DOWN bruto além da taxa (custos internos, desconto
T40/T62, impostos fora); payoff diário do desenho base.
