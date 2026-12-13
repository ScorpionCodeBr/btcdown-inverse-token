# Tese 78 — Regras de saída do detentor: o stop não entrega o número do rótulo

Data: 2026-12-13. Números de
`simulation/sim_t78_regras_saida.py` (self-checks OK),
cenário 91 cruza os mesmos números. Nada aplicado ao contrato.
Sem deploy, sem dinheiro real.

## A pergunta

As teses de uso mediram entrada (T77), tamanho (T73) e
carregamento (T72), mas nenhuma mediu a regra de saída de quem
segura DOWN: stop-loss, take-profit ou trailing stop. Posição de
US$ 90.000 por 30 dias, regras avaliadas no fechamento diário —
o desenho base rebalanceia 1x/dia, então não existe saída
intradiária para prometer. Saída vira caixa, sem reentrada.

## Os números

- **Na tendência, o stop funciona — mas sai abaixo do rótulo.**
  BTC +2%/dia por 30 dias: segurar fecha US$ 49.093,59
  (−45,45%); stop de 10% sai no dia 6 com US$ 79.725,81
  (−11,42%, não −10%); stop de 20% sai no dia 12 com
  US$ 70.624,51 (−21,53%); stop de 30% no dia 18 com
  US$ 62.562,18 (−30,49%). O overshoot é a granularidade do
  fechamento diário: a regra só enxerga o preço uma vez por dia,
  e cada dia de alta de 2% atravessa 2 pontos do nível.
- **No gap, o stop não protege nada.** BTC +50% num dia só:
  qualquer stop (10/20/30%) e o trailing saem a US$ 45.000,
  exatamente o mesmo que segurar. O dia que fere o vault é o
  mesmo dia que atravessa o stop do detentor — proteção contra
  gap é tamanho de posição (T73) ou put (T15), não regra de
  saída. Material que sugira stop como proteção contra o dia
  de +50% estaria prometendo o que a matemática não entrega.
- **No lateral, o stop é um temporizador de decay.** Com o BTC
  parado, o decay sozinho leva o DOWN a −20% em 24,32 dias a
  ±10%/dia, 93,50 dias a ±5% e 568,79 dias a ±2% (T72). No
  caminho ±10% construído, o stop de 20% dispara já no dia 15
  (US$ 71.236,49) porque a fase começa com a perna de alta
  (T61); o stop de 10% dispara no dia 1, a US$ 81.000, com o
  BTC apenas +10% no dia. Ou seja: em volatilidade alta, stop
  apertado é saída programada pelo calendário do decay, não
  proteção contra tendência.
- **No V, o stop trava a perda que segurar recuperaria.** BTC
  +2%/dia por 15 dias e depois −2%/dia por 15: segurar fecha
  US$ 89.461,51 (−0,60%); stop de 20% sai no dia 12 com
  US$ 70.624,51 e perde a recuperação inteira — US$ 18.837,00
  a menos. O espelho (queda depois alta) não dispara stop
  nenhum e o trailing de 20% sai no dia 27 com US$ 95.051,29,
  acima do segurar. A regra de saída é uma aposta em
  continuação de tendência: paga na tendência, cobra no V.
- **Take-profit e trailing trocam cauda por certeza.** Queda de
  −2%/dia por 30 dias: segurar US$ 163.022,54; take-profit de
  +50% sai no dia 21 com US$ 136.409,97 — capa US$ 26.612,57
  da tendência. Mas no crash com recuperação (−10%/dia ×5,
  +10%/dia ×5), o take-profit sai no dia 5 com US$ 144.945,90
  e o trailing de 20% no dia 8 com US$ 105.665,56, contra
  US$ 85.589,10 de segurar até o fim. Nenhuma regra domina:
  cada uma escolhe qual caminho sacrifica.
- **Como hedge, o stop desliga a proteção antes do crash.**
  Carteira de 1 BTC + US$ 90.000 de DOWN: BTC sobe +2%/dia por
  12 dias (stop de 20% dispara, DOWN vira US$ 70.624,51 de
  caixa) e então cai −50% num dia. Com stop, o patrimônio fecha
  US$ 127.695,39; segurando o DOWN, US$ 163.007,64 — o DOWN
  pagaria US$ 105.936,76 no dia do crash. Stop em posição de
  hedge é uma decisão de ficar descoberto depois da alta;
  hedge se dimensiona pelo nocional (T69/T73), não se desliga
  por regra de preço sem reentrada definida.
- **Custo de saída é pequeno perto do overshoot.** Taxa de
  resgate de 10 bps (grade) sobre a saída do stop de 20%:
  US$ 70,62, 0,08% da posição inicial — duas ordens abaixo dos
  US$ 1.375,49 de overshoot além do rótulo de −20%. O problema
  da regra de saída não é a taxa; é a granularidade diária e o
  gap.

## Leitura

Regra de saída em DOWN é aposta em continuação, não seguro:
funciona na tendência com overshoot de 0,5–1,5 ponto, não
protege do gap, vira temporizador de decay no lateral volátil
e trava a perda no V. Para o projeto: se algum material
sugerir stop/take-profit, ele precisa mostrar a tabela honesta
(gap sai a US$ 45.000 com qualquer stop; V trava −21,53% onde
segurar fecha −0,60%) e separar posição especulativa de
posição de hedge — nesta, stop sem reentrada é desligar a
proteção. Tamanho (T73) continua sendo a alavanca que limita a
perda máxima; a regra de saída só escolhe o caminho do sacrifício.

## Ressalvas

Caminhos à mão sem série real (M9); regras avaliadas só no
fechamento diário, sem intradiário, sem reentrada e com caixa
rendendo zero. Taxa de resgate de 10 bps é grade sem fonte
(M4/M8). DOWN bruto além da taxa onde dita: custos internos do
vault, desconto T40/T62, funding e impostos fora. Payoff diário
−r do desenho base, sem a fronteira intradiária do short. Nada
disto decide a Fase 2; prepara a decisão junto da T15, T61,
T69, T72, T73 e do pacote §10.
