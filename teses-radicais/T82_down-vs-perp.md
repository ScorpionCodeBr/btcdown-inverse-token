# Tese 82 — DOWN vs short perp direto: o mesmo -1x sem o reset

Data: 2026-12-13. Números de
`simulation/sim_t82_down_vs_perp.py` (self-checks OK),
cenário 95 cruza os mesmos números. Nada aplicado ao contrato.
Sem deploy, sem dinheiro real.

## A pergunta

A T81 comparou o DOWN com a put comprada; nenhuma tese mediu a
alternativa óbvia de quem tem acesso a derivativos: abrir o
short de BTC direto num perp, mesmo capital de US$ 90.000,
nocional de US$ 90.000 (1x). Num dia os payoffs são idênticos;
a diferença é o caminho — o DOWN reseta todo dia (compõe na
tendência, sangra decay σ²/dia no lateral, T72), o perp não
reseta (payoff linear no preço final, sem decay, mas com
funding, taxa taker e liquidação conforme a margem).

## Os números

- **Um dia: empate exato.** Crash −50%: os dois valem
  US$ 135.000,00; alta +50%: os dois US$ 45.000,00 (perp com
  margem cheia). A ida e volta é mais barata no perp na grade:
  taker 4,5 bps/lado custa US$ 81,00 contra US$ 180,00 de
  mint/resgate a 10 bps — o DOWN cobra 2,22x a taxa do acesso
  direto, antes de qualquer custo interno do vault.
- **Tendência: o reset compõe nos dois sentidos.** Queda
  −2%/dia por 30 dias: DOWN US$ 163.022,54 contra perp
  US$ 130.906,41 (o mesmo intrínseco linear da put da T81).
  Alta +2%/dia por 30 dias inverte: DOWN US$ 49.093,59 contra
  perp US$ 16.977,46 — o perp perde US$ 73.022,54 porque o
  nocional não encolhe; o DOWN desliga a própria exposição ao
  cair. O reset é convexidade gratuita na tendência e decay
  no lateral: é o mesmo mecanismo.
- **Lateral: o perp não sangra.** BTC parado em 30 dias: perp
  US$ 90.000,00 brutos contra DOWN US$ 68.345,29 a ±10%/dia
  (−24,06%) e US$ 88.946,97 a ±2%/dia (−1,17%). Quem espera
  lateral e tem acesso ao perp paga só funding e taxa; o
  DOWN cobra σ² realizado.
- **Funding: a régua é σ², o dobro da do vault.** Com BTC
  parado, funding de +3 bps/dia paga US$ 810,00 em 30 dias ao
  short direto (e −3 bps/dia cobra os mesmos US$ 810,00). O
  funding que iguala o decay do DOWN é f* = σ²/dia: 4,00
  bps/dia a σ = 2%/dia, 9,00 a 3%, 25,00 a 5% — o dobro do
  f* = σ²/2 da T72, porque o vault recebe funding sobre o
  short 2x e o detentor direto só sobre 1x. Abaixo disso, na
  grade, o perp direto carrega o hedge mais barato que o
  DOWN; acima, o vault repassa funding que o direto não tem.
- **Margem é a fronteira que o DOWN esconde.** Margem isolada
  de 10%/20%/50%/100% do nocional zera com alta de
  +10%/+20%/+50%/+100% (antes de manutenção). Margem de 20%
  (US$ 18.000,00) libera US$ 72.000,00 (80% do capital), mas
  numa alta de +10%/dia liquida no dia 1,91; margem cheia
  liquida no dia 7,27 (+100% acumulado); o DOWN na mesma alta
  gradual fecha o dia 10 com US$ 31.381,06 e nunca zera em
  prazo finito. O preço dessa sobrevivência é travar 100% do
  capital e pagar o decay — e o risco não some: ele migra
  para o short 2x do vault, cuja fronteira intradiária é
  +50% (cenários 20–22). O detentor do DOWN trocou gerenciar
  margem por confiar no keeper e no fundo de seguro.

## Leitura

Para quem tem acesso a perp e sabe gerenciar margem, o DOWN
não ganha no payoff de um dia nem no lateral — ganha em três
coisas: convexidade de tendência sem rebalancear à mão,
sobrevivência à alta gradual sem top-up, e não precisar de
conta/margem (o token é o produto). O cliente honesto é esse:
quem não tem acesso, não quer gerenciar liquidação, ou quer o
payoff composto. Para o projeto: (1) material de comparação
(T39/T69/T81) deve mostrar o perp direto ao lado, com a régua
funding vs σ²; (2) a taxa de 10 bps é 2,22x a ida e volta
taker da grade — defender a taxa exige vender a convexidade e
a ausência de margem, não o -1x em si; (3) o argumento de
capital liberado (80% a margem de 20%) é do perp, não do
DOWN — não prometer eficiência de capital que o desenho não
tem. Nada disto decide a Fase 2; prepara a decisão junto da
T39, T69, T72, T73, T81 e do pacote §10.

## Ressalvas

Grades ilustrativas sem fonte (M4): margens, funding
±3 bps/dia, taker 4,5 bps/lado (grade já usada nos cenários
centrais), mint/resgate 10 bps (ponta do invariante).
Liquidação grossa, antes de margem de manutenção e taxa de
liquidação — a real vem antes. Funding sobre o nocional a
mercado, sem ADL, sem risco de venue/custódia do perp e sem o
desconto T40/T62 do DOWN. Caminhos à mão sem série real (M9);
DOWN bruto além da taxa onde dita (custos internos, funding
do vault e impostos fora); payoff diário do desenho base.
