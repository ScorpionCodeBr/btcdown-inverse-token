# Tese 57 — Janela de migração de venue: delta 0 ou delta −2?

> Tese radical, 2026-12-12. Não é decisão tomada. Números de
> `simulation/sim_t57_migracao_venue.py` (stdlib only, self-checks
> passam) e `results_t57_migracao_venue.csv`; cenário 70 da
> simulação principal cruza os mesmos números. Grades de movimento
> (±10%, +50%, +60%, ±10%/dia com a janela presa) são ilustrativas,
> sem fonte no repo — se algum par de venues permite fechar e abrir
> atomicamente (mesma chain, fills síncronos) é verificação do M4,
> não afirmação desta tese sobre nenhum venue específico.

## A premissa questionada

A T27 precificou **dividir** o short entre venues e a T50 a margem
presa na ponte, mas ninguém precificou **mover** o short de uma
venue/adapter para outra com o vault vivo — upgrade do adapter,
saída de uma venue, troca de venue da Tese 4. As duas pernas não
são simultâneas por decreto: fechar antes deixa **delta 0** (caixa,
sem exposição inversa) durante o gap; abrir antes deixa
**delta −2** (dois shorts de 1x) durante o overlap. Nos dois casos
o produto deixa de ser −1x exatamente durante a operação que
ninguém modelou — e no overlap a fronteira de morte cai pela
metade, de +100% para +50%.

Modelo (pacote §10: colateral USDC, short 1x, lote semanal, maker
0,03%/lado, funding +5,6%/ano): NAV US$ 90.000, supply 900 DOWN a
US$ 100. `NAV(delta, r) = max(90.000·(1 + delta·r), 0)`; alvo
delta −1; erro = NAV − NAV alvo.

## Números

| Caso | Delta | BTC | NAV | NAV alvo | Erro vs alvo |
|---|---:|---:|---:|---:|---:|
| Normal | −1 | +10% | US$ 81.000 | US$ 81.000 | US$ 0 |
| Fecha antes (gap) | 0 | +10% | US$ 90.000 | US$ 81.000 | +US$ 9.000 |
| Fecha antes (gap) | 0 | −10% | US$ 90.000 | US$ 99.000 | −US$ 9.000 |
| Abre antes (overlap) | −2 | +10% | US$ 72.000 | US$ 81.000 | −US$ 9.000 |
| Abre antes (overlap) | −2 | −10% | US$ 108.000 | US$ 99.000 | +US$ 9.000 |
| Overlap, fronteira | −2 | +50% | US$ 0 | US$ 45.000 | −US$ 45.000 |
| Overlap | −2 | +60% | US$ 0 | US$ 36.000 | −US$ 36.000 (shortfall bruto US$ 18.000) |
| Tranches k=10, fecha | −0,9 | +10% | US$ 81.900 | US$ 81.000 | +US$ 900 |
| Tranches k=10, abre | −1,1 | +10% | US$ 80.100 | US$ 81.000 | −US$ 900 |
| Tranches k=4, fecha | −0,75 | +10% | US$ 83.250 | US$ 81.000 | +US$ 2.250 |
| Tranches k=4, abre | −1,25 | +10% | US$ 78.750 | US$ 81.000 | −US$ 2.250 |
| Meio de época, taxa fecha+abre | −1 | 0% | US$ 89.946 | US$ 90.000 | −US$ 54 |
| No settle semanal (incremental) | −1 | 0% | US$ 90.000 | US$ 90.000 | US$ 0 |
| Gap de 1 dia, funding perdido | 0 | 0% | US$ 89.986,19 | US$ 90.000 | −US$ 13,81 |
| Overlap de 1 dia, funding dobrado | −2 | 0% | US$ 90.013,81 | US$ 90.000 | +US$ 13,81 |
| Gap preso 7 dias, −10%/dia | 0 | −52,17% | US$ 90.000 | US$ 136.953,28 | −US$ 46.953,28 |
| Overlap preso 4 dias, +10%/dia | −2 | +46,41% | US$ 6.462 | US$ 48.231 | −US$ 41.769 |
| Gap preso 4 dias, +10%/dia | 0 | +46,41% | US$ 90.000 | US$ 48.231 | +US$ 41.769 |
| Atômico fecha+abre (se viável) | −1 | +10% | US$ 81.000 | US$ 81.000 | US$ 0 |

## Leitura

1. **As duas sequências erram o mesmo tanto, em direções opostas —
   mas só uma mata.** Com BTC +10% durante a janela, gap e overlap
   erram US$ 9.000 (10% do NAV) contra o alvo, um para cada lado;
   com −10%, idem espelhado. A assimetria está na cauda: o gap
   nunca zera o vault (delta 0 é caixa), o overlap zera a +50% —
   metade da fronteira publicada — e a +60% deixa shortfall bruto
   de US$ 18.000 para venue/seguro (quem absorve é T51). Fechar
   antes troca risco de morte por risco de **não ser o produto**:
   no crash durante o gap o holder perde o ganho que comprou
   (−US$ 9.000 a −10%), e no rally ganha o que não comprou
   (+US$ 9.000) — windfall errado também é quebra de promessa, e
   mint/resgate abertos durante a janela precificam um delta que
   não é o publicado.
2. **Margem é o segundo preço do overlap.** Abrir antes exige
   margem para dois shorts de 1x: ou capital extra pré-posicionado
   na venue nova (até outro NAV inteiro, parado — primo do buffer
   da T50), ou margem dividida 45/45, e aí cada perna é 2x
   alavancada e o equity da perna zera a +50% (mm = 0; T51 puxa
   para baixo) — a mesma fronteira da linha F, agora por perna.
   O gap não pede margem nova: o caixa do fechamento financia a
   abertura. Quem escolhe overlap sem declarar de onde vem a
   segunda margem escolheu alavancagem sem dizer.
3. **Tranches dividem o erro por k — e multiplicam o resto.**
   Migrar em k fatias deixa só 1/k do NAV em trânsito: erro a
   +10% cai de US$ 9.000 para US$ 2.250 (k=4) ou US$ 900 (k=10),
   nas duas sequências, e a fronteira do overlap em fatia sobe de
   +50% para +100%/(1+1/k) (+90,91% a k=10). O preço: custo fixo
   por fatia (9·F a mais a k=10 — US$ 45 na grade F=US$ 5 da T53),
   janela total mais longa se cada fatia leva o mesmo tempo de
   parede, e k chances de uma perna falhar no meio. Taxa
   proporcional não muda: fecha+abre sobre o nocional inteiro
   custa os mesmos US$ 54 (2 × 0,03% × US$ 90.000) em qualquer k.
4. **O calendário é a mitigação barata; a falha é o caso caro.**
   Migrar **no** settle semanal — fechar na venue velha como o
   settle já faria e abrir na nova em vez de reabrir na velha —
   torna a taxa proporcional incremental zero (US$ 0 contra
   US$ 54 no meio da época) e encolhe a janela ao intervalo entre
   as pernas do lote. Funding da janela é troco (US$ 13,81/dia no
   baseline: gap perde, overlap ganha dobrado; sinal inverte com
   funding negativo). O caso que domina é a segunda perna falhar:
   gap preso 7 dias num crash de −10%/dia entrega US$ 90.000
   contra US$ 136.953,28 do alvo (−US$ 46.953,28, o produto
   ausente na hora de pagar); overlap preso 4 dias a +10%/dia
   deixa US$ 6.462 contra US$ 48.231. Janela presa é T35 (keeper)
   com delta errado — precisa de prazo máximo e regra de aborto
   (reabrir na venue velha) declarados antes, não durante.

## Trade-off e recomendação (sem decidir)

A favor de tratar: a regra declarativa ("migração só no settle
semanal, fecha-antes em tranches k=…, mint/resgate pausados ou
precificados pelo delta real durante a janela, prazo máximo com
aborto para a venue velha") custa quase nada e fecha o único
intervalo em que o delta publicado é falso por construção. Contra
desenho novo: migração pode ser evento raro (uma troca de venue na
vida do produto), atômico fecha+abre pode existir para algum par
de venues e zerar o problema (não verificado), tranches e pausa
de fluxo são peças operacionais novas, e migração forçada
(venue morrendo, T27) não espera o calendário — aí a escolha
gap vs overlap é entre não-ser-o-produto e fronteira pela metade,
sob estresse. Recomendação: declarar a sequência padrão e o prazo
máximo da janela junto do pacote §10; verificar no M4, por par de
venues candidatos, atomicidade/fills síncronos, margem exigida
para o overlap e tempo de parede por perna; decidir junto com o
pacote §10, a Tese 4, a T23, a T27, a T35 e a T50. Nenhuma mudança
de contrato nesta rodada.
