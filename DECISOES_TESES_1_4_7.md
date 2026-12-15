# Material de decisão — Teses 1, 4 e 7 (BTCDOWN)

**Data:** 9 de dezembro de 2026
**Autor:** Muse, a pedido do responsável pelo projeto
**Status:** material de decisão — **nada aqui está decidido**. O responsável pelo projeto decide.
**Escopo:** só trabalho local; nada subido ao GitHub, sem mainnet, sem dinheiro real, sem token criado. Nenhum cenário novo foi criado. **Nota (2026-12-10 14:36):** a frase original desta linha dizia que nenhum código ou whitepaper tinha sido modificado — só este arquivo. Isso valia na criação (09/12); a re-derivação C3 da rodada das 12:36 de 10/12 corrigiu comentários e documentação em `WHITEPAPER.md` §10, `docs/RISKS.md` §5, `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`, `simulation/simulate.py`, `simulation/README.md` e no NatSpec de `contracts/BTCDownVault.sol` (taxas do GMX 0,04–0,06% → 0,05–0,07% por lado). Nenhum número de cenário, fórmula ou comportamento de contrato mudou nessas correções.

## Base e verificação

- Fontes: `RELATORIO_VIABILIDADE.md` (§§ 4–8 e §10), `simulation/simulate.py`, `simulation/README.md`, `WHITEPAPER.md` §10, `docs/RISKS.md` §5, `docs/ARCHITECTURE.md` (keeper), `contracts/adapters/GMXAdapter.sol` (TODO 7), `ADVERSARIAL_REVIEW_2026-12-09.md` (C1).
- Verificação: `python3 simulation/simulate.py` rodado em 2026-12-09, saída 0, todas as checagens internas passaram (exemplo de referência confere; `results.csv` regenerado localmente). Todos os números abaixo vêm dessa execução ou dos arquivos citados — nenhum número foi inventado.
- **Limite de escopo desta tarefa:** foram usados só os cenários **1–24**. O arquivo local `simulate.py` já contém também os cenários 25–26 (despeg do USDC e swap de resgate, Tese 11), mas eles ficaram fora deste material por instrução expressa da tarefa. Se o responsável pelo projeto quiser, entram numa revisão posterior. **Adendo 2026-12-09 23:36:** a revisão posterior aconteceu — os cenários 25–26 foram incorporados na seção "Adendo — cenários 25–26" abaixo; nenhum cenário novo foi criado.
- Convenção dos números: NAV inicial US$ 90.000, DOWN inicial US$ 100, BTC inicial US$ 90.000, em todos os cenários citados.

## Resumo das recomendações (o detalhe está em cada seção)

| Tese | Recomendação | Em uma frase |
|---|---|---|
| 1 vs 2 | **Tese 1 — liquidação preguiçosa** | Liquidar tudo todo dia custa −48% a −67%/ano; realizar só o giro cai para −1% a −6%/ano. A Tese 2 prova o problema, não o resolve. |
| 4 | **Aprovar a reconciliação do nocional** (a Tese 4 como escrita no relatório) | Sem ela, mint/redeem precificam um hedge que pode não existir; a assincronia do GMX é falha silenciosa, não atraso tolerável. |
| 7 | **Aprovar a desalavancagem parcial, com regra escrita** | Um único dia de +50% zera o vault (cenário 20); reduzir o short para ~1,5x perto do zero troca −1x exato por sobrevivência. |

**Dependência entre as decisões (ler antes de decidir):** o relatório (§8, item 0) coloca primeiro a decisão do **pacote fora da caixa (§10: colateral USDC + lote semanal + Hyperliquid maker)**. Se esse pacote for aceito, ele **dispensa a Tese 1** (o redesenho mais caro) e muda a Tese 7 (com short de 1x, o limite de liquidação já vai para ~+100%). As recomendações abaixo assumem que o desenho atual (colateral wBTC, short 2x) continua — se o pacote for aceito, a Tese 1 sai da mesa e a Tese 7 vira quase desnecessária. A ordem sensata de decisão é: **pacote §10 → Tese 1 vs 2 → Tese 4 → Tese 7**.

---

## Adendo — cenários 25–26 (revisão posterior, 2026-12-09 23:36)

Os cenários 25–26 já existiam no `simulate.py` local quando este material foi criado, mas ficaram fora por escopo daquela tarefa. Os números abaixo foram conferidos nesta rodada por execução da simulação (saída 0, exemplo de referência OK) e cálculo independente em Decimal — nenhum número novo foi criado aqui, e nenhum cenário novo foi adicionado.

**Cenário 25 — despeg do USDC (Tese 11, M6):** BTC parado a US$ 90.000 por 10 dias, peg 0,87 nos dias 2–8 (mínima de março de 2023) e repeg do dia 9 em diante. NAV PEG **US$ 78.300** (DOWN US$ 87, resgate 0,8700 BTC) nos 7 dias de despeg, e de volta a US$ 90.000 com o repeg: **−13% independente do BTC**, perda de US$ 11.700 por 1 BTC depositado — e a perda só se realiza para quem resgata durante o despeg. Premissa: a venue marca USDC a US$ 1,00 (como a Hyperliquid), então a margem do short não é tocada; se marcasse ao preço do despeg, a margem cairia 13% também e o limite de liquidação apertaria — efeito de segunda ordem, não modelado.

**Cenário 26 — swap de resgate (Tese 11, M6):** o caminho do cenário 4 com impacto de 100 bps no swap de saída (o vault compra wBTC com USDC ao resgatar). Resgate SWAP **7,3644 BTC** em vez de 7,4388 — haircut de **0,0744 BTC (US$ 2.334,37)**, **2,48x** os 0,03 BTC que os mesmos 100 bps custam no resgate de 3 BTC do cenário 1: o custo escala com o múltiplo do resgate, e os maiores resgates acontecem exatamente no crash. Os 100 bps são premissa ilustrativa de estresse, não cotação de venue (10 bps → 7,4313 BTC; 500 bps → 7,0668 BTC). Combinados, despeg e swap multiplicam: 0,87 × 0,99 = **0,8613**.

### O que os cenários 25–26 mudam nas decisões

1. **Pacote §10 / Tese 11 — o pacote ganha um risco novo que os números 1–24 não mostram.** O despeg do USDC é um penhasco de **colateral**, não de alavancagem: −13% no NAV sem o BTC se mexer. A desalavancagem (Tese 7) não protege contra ele, porque o golpe é no colateral, não no short. O −1,55%/ano do pacote continua valendo como custo de execução, mas não é o custo total do pacote: quem resgata durante um despeg paga os 13% por cima. A decisão do pacote precisa pesar isso — e o relatório §10 já cita o cenário 25 ao lado do −1,55% no parágrafo do pacote ("E um risco novo que o −1,55%/ano não inclui: o despeg do USDC (cenário 25: −13% no NAV com o BTC parado, se o USDC for a US$ 0,87)"); o parágrafo "Efeito combinado" do mesmo §10 ainda vendia os ~−1,55%/ano sem a ressalva — corrigido na rodada de 2026-12-10 00:36, que acrescentou ali a frase com os cenários 25–26. (Nota da correção: a versão anterior deste adendo dizia que "o §10 não o menciona" — desatualizada, porque o parágrafo do pacote já o citava; o que faltava era só o "Efeito combinado".)
2. **Tese 1 vs 2 — a disciplina de números líquidos passa a incluir o swap de saída.** O cenário 26 mostra que o swap não é desprezível nos resgates grandes (0,0744 BTC no melhor cenário de ganho). A Tese 2, como disciplina de publicação, passa a incluir o swap; a Tese 1 não é afetada — o swap é custo de saída, não de liquidação diária. Recomendação da Tese 1 mantida.
3. **Tese 7 — sem mudança de recomendação.** A desalavancagem protege contra o penhasco de +50% do short, não contra o despeg do colateral. Se o pacote §10 for aceito, a Tese 7 continua quase desnecessária pelo limite de ~+100%, mas o despeg passa a ser o penhasco restante do pacote — e nenhum mecanismo do plano atual o mitiga. Diversificar o colateral (wBTC + USDC) seria tese nova, fora deste material.
4. **Tese 4 — sem mudança.** Nenhum dos 26 cenários modela assincronia; os cenários 25–26 assumem execução instantânea como os demais.

---

---

## Tese 1 vs Tese 2 — Liquidação preguiçosa vs precificar os custos no modelo

### O que é cada uma

- **Tese 1 (liquidação preguiçosa):** em vez de liquidar 100% do PnL e do funding a cada operação, o vault contabiliza o PnL não realizado no NAV (`NAV = saldo wBTC × P + PnL não realizado`) e só realiza o necessário: o suficiente para pagar o resgate em curso e reancorar a referência. O resto continua como posição aberta. Exige redesenho da contabilidade: `IPerpAdapter` ganha o PnL não realizado como fonte de verdade do NAV; `_settle` vira liquidação parcial por necessidade; novos testes de contabilidade.
- **Tese 2 (precificar os custos):** manter a liquidação total, mas incluir todos os custos na simulação e nas taxas e republicar os cenários como retorno **líquido**. Esforço pequeno (só simulação). O próprio relatório diz: **"Tese 1 ou Tese 2 — não as duas"**, e que a Tese 2 "serve como prova de que a Tese 1 é necessária, não como solução".

### Os números já medidos

**O custo de liquidar tudo, todo dia (o problema):**

| Modo | Custo por liquidação completa | Arrasto anualizado (composto) |
|---|---|---|
| GMX v2 (0,05–0,07% por lado) | 0,20–0,28% do NAV | **−51,8% a −64,1%/ano** |
| Hyperliquid taker (0,045% por lado) | 0,18% do NAV | **−48,2%/ano** |
| Hyperliquid maker (0,015% por lado), diário | 0,06% do NAV | **−19,7%/ano** |
| Hyperliquid maker, semanal | 0,06% por liquidação | **−3,1%/ano** |
| Pilha completa diária (taker + borrow 2 bps/dia + impacto 2 bps = 0,30% do NAV/dia) | 0,30% do NAV | **−66,6%/ano** |

Os anualizados foram verificados na execução: `(1 − 0,0018)^365 − 1 = −48,2%`; `(1 − 0,0006)^365 − 1 = −19,7%`; `(1 − 0,0006)^(365/7) − 1 = −3,1%`; `(1 − 0,003)^365 − 1 = −66,6%`; `(1 − 0,002)^365 − 1 = −51,8%` e `(1 − 0,0028)^365 − 1 = −64,1%` (GMX com as taxas atuais). Nota (2026-12-10 09:36): o resumo, a ressalva 2, o trade-off e a recomendação diziam "−48% a −67%/ano"; corrigido para "−44% a −67%/ano" porque o modo mais barato da tabela acima é o GMX no piso (0,04%/lado → −44,3%/ano). **Nota (2026-12-10 10:36): essa correção das 09:36 estava errada — o piso de 0,04%/lado do GMX vinha da auditoria interna de 2026-12-08 e já estava desatualizado.** A revisão adversarial (C3, `ADVERSARIAL_REVIEW_2026-12-09.md`) conferiu a tabela pública de taxas do GMX v2 em 2026-12-09 e encontrou 0,05–0,07% por lado (0,05% para ordens limite/trigger, ~0,07% para ordens a mercado); conferência ao vivo em 2026-12-10 confirma 0,05–0,07% (fontes: GMX v2 fee schedules e tutoriais 2026). Com as taxas atuais, a liquidação completa diária no GMX custa 0,20–0,28% do NAV/dia, ou seja, **−51,8% a −64,1%/ano** — cerca de 7–8 pontos por ano pior que os −44,3% a −58,4% da tabela antiga, e **mais cara que o taker da Hyperliquid (−48,2%)**. Por isso o piso do intervalo volta a ser "−48%": entre os modos de liquidação diária a mercado (taker), o mais barato agora é o taker da Hyperliquid, não o GMX. O maker diário (−19,7%) continua fora do intervalo porque depende de ordens limite que podem não executar (Tese 3) — o intervalo conta só execução a mercado garantida. O "−48%" de "de −48% para −1% a −6%" continua certo: é o baseline taker da Hyperliquid (−48,2%), não o piso do intervalo. E o custo escala com o número de operações, não só com rebalanços: cada depósito e cada resgate também dispara uma liquidação. As taxas de fluxo de 0,10% não financiam isso. **Concluído em 2026-12-10 10:41:** a re-derivação pedida pelo C3 foi aplicada no `RELATORIO_VIABILIDADE.md` (resumo, §4.1, §6 e fórmulas §7, com nota de correção datada em §4.1) — sem mudar a recomendação desta tese.

**O efeito da Tese 1 (só sobre o giro do dia, taker Hyperliquid):**

| Giro diário | Custo/ano (vs. −48,2% liquidando tudo) |
|---|---|
| 2% do NAV | −1,31% |
| 5% do NAV | −3,23% |
| 10% do NAV | −6,36% |

Ou seja: de −48% para **−1% a −6% ao ano**. É a correção isolada de maior impacto do projeto.

**A escada de volatilidade (o que o mês lateral custa — decaimento do modelo, não da execução):**

| Regime lateral, 30 dias, BTC termina onde começou | Decaimento bruto | Líquido da pilha completa diária (0,30%/dia) |
|---|---|---|
| ±2%/dia (cenário 18) | **−1,17%** (NAV US$ 88.946,97) | **−9,69%** (cenário 19, NAV US$ 81.276,09) |
| ±5%/dia (cenário 23) | **−6,91%** (NAV US$ 83.781,36) | **−14,96%** (cenário 24, NAV US$ 76.535,21, DOWN US$ 85,04, resgate 0,8504 BTC) |
| ±10%/dia (cenário 3, 10 dias) | −8,77% (NAV US$ 82.110,34); −24,06% extrapolado para o mês | −10,42% em 10 dias, só de taker (cenário 8, NAV US$ 80.624,06) |

O decaimento escala com o **quadrado** do movimento diário (cada ciclo de 2 dias multiplica o NAV por 0,99922 a ±2%, 0,99524 a ±5% e 0,9818 a ±10%). Dois pontos que a escada deixa claros:

1. **O cenário 24 é o número mais honesto do mês lateral que o repo tem:** ±5%/dia, líquido da pilha completa, −14,96% em 30 dias — pior que os −10,42% do cenário 8, porque o horizonte mais longo e a pilha mais pesada pesam mais que o decaimento mais leve. A diferença entre os cenários 19 e 24 (US$ 81.276,09 vs US$ 76.535,21) é volatilidade pura: a pilha custa os mesmos 0,30% do NAV por dia nos dois caminhos.
2. **A Tese 1 não cura o decaimento.** Mesmo com liquidação preguiçosa perfeita (custo zero), o mês lateral a ±5% ainda custa −6,91% e a ±2% ainda custa −1,17% — o decaimento é do modelo −1x diário, não da execução. O que a Tese 1 cura é o sangramento de −48% a −67%/ano por cima dele.

**O que o funding cobre e o que não cobre:** o baseline da Hyperliquid (+3 bps/dia sobre o nocional 2x = +0,06% do NAV/dia, +21,9%/ano simples) cobre com folga o rebalanço maker semanal (−3,1%/ano; cenário 13: NAV líquido US$ 82.556,18, acima do bruto do cenário 3), mas **não cobre a pilha completa diária** (0,30%/dia vs 0,06%/dia de funding). Ou seja: funding não salva a liquidação total diária; só a liquidação preguiçosa (ou o lote semanal) salva.

**Nota (2026-12-10 19:36, M2 da revisão adversarial — baseline de funding defasado):** o "+21,9%/ano" do parágrafo acima é o baseline de **2025**, não a taxa corrente — até aqui este material o tratava como "o baseline da Hyperliquid" sem a ressalva, embora o relatório já listasse o M2 como achado confirmado sem dispor dele. A taxa de 2026 até o fim de novembro é cerca de metade: **5,6%/ano sobre o nocional (≈ +11,2%/ano do NAV, ~+0,03%/dia), com 20,1% das horas negativas**, e o componente de juros (0,01%/8h ≈ 10,95%/ano) **não** é um piso estrutural — a fórmula do funding permite valores abaixo dele e negativos (a média de 2026 já está abaixo dele). Re-derivação com a taxa de 2026: a conta combinada (maker semanal −3,1%/ano + funding) cai de +0,051%/dia para **≈ +8,1%/ano antes do decaimento** — ainda positiva, com margem bem mais fina; o funding continua sem cobrir a pilha completa diária (0,03%/dia vs 0,30%/dia — 10x aquém, não 5x); e a taxa de performance de 20% da Tese 9 renderia ~+2,24%/ano, abaixo dos −3,1%/ano do custo maker semanal (no cenário 14: reserva de ~US$ 50 em 10 dias contra US$ 51,29 de liquidação — ~1,0x, não 1,9x). Os cenários 12–15 continuam válidos como sensibilidade ao baseline de 2025, não como taxa corrente — nenhum cenário muda. **A recomendação da Tese 1 não muda** — o funding mais fino reforça que só a liquidação preguiçosa (ou o lote semanal) salva. No pacote §10 (short 1x, colateral USDC), o funding à taxa de 2026 seria ~+5,6%/ano, ainda ~3,6x o custo de −1,55%/ano — a conclusão do pacote também não muda, só a margem. Correção aplicada também no `RELATORIO_VIABILIDADE.md` (Tese 5 e Tese 9, notas datadas de 2026-12-10).

**Nota (2026-12-11, M8 da revisão adversarial — funding correlacionado com o caminho):** os cenários 12–15 tratam o funding como constante, mas o funding real segue o prêmio perp–spot: positivo em rally (o short recebe enquanto perde), negativo em crash (paga enquanto ganha) — hedge parcial do PnL direcional. Cenário 31 novo na simulação (funding = 1,53 + 300·r bps/dia sobre o nocional 2x; inclinação ilustrativa, não calibrada — calibrar é M9): crash −10%/dia ×10 termina em US$ 221.630,90 (funding pago US$ 7.947,60) contra US$ 234.713,24 no constante +3 bps/dia — o constante superestima o crash; rally +5%/dia ×10 termina em US$ 55.791,21 contra US$ 54.227,63 no constante — o short é mais resiliente. O baseline passa a ser citado como distribuição (2026: 5,6%/ano sobre o nocional, 20,1% das horas negativas), não constante. **Nenhuma recomendação muda** (Teses 1, 4, 7 e pacote §10); muda a leitura: funding citado sem o caminho está incompleto. Disposição completa no `RELATORIO_VIABILIDADE.md` (nota do M8, 2026-12-11).

**Nota (2026-12-11, M9 da revisão adversarial — sem backtest em história real):** harness pronto em `simulation/backtest_m9.py` (CSV diário real `date,close[,funding_bps_per_day]`; trilhas bruta diária 2x, diária 2x com liquidação C1 a +50%/dia e pacote §10 semanal 1x; distribuição de janelas móveis 30/90/365 dias com percentis e fração liquidada). Self-checks sintéticos passam, mas **nenhuma rodada empírica foi feita** — o repo não tem série real de BTC, e número sintético não é evidência. Fechar o M9 = rodar sobre fechamentos reais 2020–2026 com proveniência; é essa rodada que calibra o M8 e decide T17/T18. **Nenhuma recomendação muda**; muda que a lacuna agora é só de dados, não de engenharia. Disposição completa no `RELATORIO_VIABILIDADE.md` (nota do M9, 2026-12-11).

**O custo adiado para a saída — o caso de concentração do resgate (M5 da revisão adversarial, quantificado 2026-12-10 23:36):** a Tese 1 não elimina o custo de liquidação — adia-o para a saída. O caso pedido pelo revisor (50% do NAV resgatado num dia após uma queda de 30% do BTC), calculado pela aritmética direta da fórmula documentada (não é cenário novo): BTC a US$ 63.000 após −30% num dia → NAV **US$ 117.000** (DOWN US$ 130), composto de 1 BTC em wBTC (US$ 63.000) + PnL não realizado do short (US$ 54.000). Um resgate de 50% do NAV (US$ 58.500 = 450 DOWN) é pago com 0,9286 BTC do saldo. Dois ramos:

- **Sem reancorar o short:** o short continua em US$ 180.000 = **3,08x o NAV restante** (US$ 58.500) e a exposição líquida dos restantes vira **−2,08x** (não −1x): um dia de +10% do BTC no dia seguinte custaria **−20,8%** a quem ficou, em vez dos −10% prometidos. E 92,3% do NAV restante (US$ 54.000 de US$ 58.500) é PnL não realizado — promessa da perp, não wBTC no vault.
- **Reancorando proporcionalmente** (fechar US$ 63.000 de nocional, 35% do short, para voltar a 2x o NAV restante): realiza US$ 18.900 de ganho; a taxa taker para fechar é 0,045% × US$ 63.000 = **US$ 28,35** (0,048% do resgate; 0,024% do NAV pré-resgate). A taxa de resgate existente (0,05% = US$ 29,25 neste resgate) cobre aproximadamente esse fechamento nesta escala — mas o custo do swap USDC→wBTC sobre os US$ 18.900 realizados continua sem número (TODO 11), e a taxa cai sobre os restantes se não for cobrada de quem resgata. Na saída total (100% do NAV após a mesma queda), fechar o short inteiro custa US$ 81 de taker (0,069% do NAV) + o swap sobre os US$ 54.000 de ganho.

Conclusão do M5: num ambiente de resgate alto — um crash, quando todos saem ao mesmo tempo — o custo realizado tende ao custo da liquidação total; ele pousa sobre quem resgata (se a taxa de resgate o cobrar) ou sobre quem fica (se o vault absorver). **A recomendação da Tese 1 não muda** — o custo por evento (~0,02–0,07% do NAV) continua ordens de magnitude abaixo dos −48% a −67%/ano da liquidação diária — mas a Tese 1 só é completa com a regra de reancoragem (fechar proporcionalmente a cada resgate) e com a regra de reconciliação entre o mark price da perp (que marca o PnL não realizado) e o spot do oráculo (que precifica mint/resgate): sem ela, a divergência entre os dois preços é uma opção gratuita para quem cunha ou resgata contra o mais barato. Essa segunda regra não tem número no repo e não foi quantificada aqui — ver pergunta 4 abaixo.

### Trade-off

| | Tese 1 — liquidação preguiçosa | Tese 2 — precificar os custos |
|---|---|---|
| Custo de carregar | −1% a −6%/ano (depende do giro) | −48% a −67%/ano — o produto morre parado |
| Esforço | Médio — redesenho da contabilidade (`IPerpAdapter`, `_settle`, testes novos) | Pequeno — só simulação |
| Risco novo | Contabilidade com PnL não realizado (NAV depende de leitura do adapter; erro de leitura vira erro de preço de mint/resgate) | Nenhum risco novo — mas nenhum problema resolvido |
| Honestidade | Exige publicar os números líquidos mesmo assim (senão repete o erro da §4.3) | Os números ficam honestos, o produto continua inviável |
| Compatibilidade | É pré-requisito prático das Teses 3 e 4 (não adianta rebalanço maker barato se cada operação liquida tudo) | Compatível com tudo, porque não muda nada |

### Recomendação: Tese 1

Escolher a **Tese 1**. O motivo é aritmético, não de preferência: a Tese 2 deixa o custo anual entre −48% e −67% do NAV — maior que qualquer ganho plausível de um direcional de curto prazo e maior que o próprio decaimento que o produto assume. Nenhum desenho sobrevive a isso, e a Tese 2 nem pretende que sobreviva: o relatório a define como demonstração da necessidade da Tese 1. A Tese 1 é o único caminho dentro do desenho atual (colateral wBTC) que leva o custo de execução para a mesma ordem de grandeza do decaimento (−1% a −6%/ano vs −1,17% a −6,91% ao mês lateral, conforme o regime).

Duas ressalvas honestas que acompanham a recomendação:

1. **A Tese 1 não dispensa a disciplina da Tese 2.** Os cenários devem continuar sendo publicados líquidos (a simulação já faz isso nos cenários 8–11, 13–15, 19 e 24) — a diferença é que, com a Tese 1, os números líquidos passam a ser de um produto viável em vez de um atestado de óbito. Não é "as duas teses": é a Tese 1 como mecanismo, com a transparência de números líquidos como obrigação de publicação.
2. **Se o pacote §10 for aceito, a Tese 1 é dispensada.** Com colateral USDC + lote semanal + maker, o custo cai para ~−1,55%/ano por construção, sem redesenhar a contabilidade. Decidir a Tese 1 antes do pacote seria pagar o redesenho mais caro do plano para depois jogá-lo fora.

### O que o responsável pelo projeto precisa decidir (Tese 1 vs 2)

1. **Primeiro: aceita o pacote fora da caixa (§10 — colateral USDC + lote semanal + Hyperliquid maker)?** Se sim, a Tese 1 sai da mesa e esta decisão vira outra (a da Tese 11). Se não, segue abaixo.
2. **Tese 1 ou Tese 2?** (Recomendação: Tese 1.)
3. Se Tese 1: **aceita o redesenho da contabilidade** — NAV passando a incluir PnL não realizado lido do adapter, com o risco novo que isso traz (a leitura do adapter vira fonte de verdade do preço de mint/resgate)?
4. **Se Tese 1: quem paga o custo de reancoragem do resgate, e por qual preço se marca o NAV?** (a) O resgate reancora o short proporcionalmente (fechar a fração correspondente do nocional) e o custo (taker + swap USDC→wBTC) é cobrado de quem resgata, via taxa de resgate, ou absorvido pelos restantes? (b) Qual a regra de reconciliação entre o mark price da perp (que marca o PnL não realizado) e o spot do oráculo (que precifica mint/resgate) — qual preço vale quando divergem, e com que tolerância? Sem essas duas regras a Tese 1 não é implementável — ver o caso de concentração (M5) acima.

---

## Tese 4 — Execução assíncrona no adapter (reconciliação do nocional)

### O que é

No GMX v2, a chamada do vault **só cria a ordem** — um keeper executa depois, a outro preço, ou nunca. A fórmula do NAV pressupõe o short em exatamente 2x no instante em que `adjustShort` retorna, e `currentNavUsd()` nunca lê o nocional real de volta. A Tese 4 (relatório §5) é a correção: **antes de cada mint/redeem, o vault lê `shortNotionalUsd()` e compara com o alvo (2x NAV)**; divergência acima de uma tolerância (ex.: 2%) → a operação reverte ou pausa; ordens pendentes travam novas operações até liquidarem; falha de execução vira estado explícito, não silêncio. Esforço médio. O `GMXAdapter.sol` já registra isso como TODO 7 ("handle GMX async execution (order created != executed)"), e o whitepaper §10 e `docs/RISKS.md` §5 deixam a forma em aberto — "executar de forma síncrona, reconciliar o nocional real antes do próximo mint/redeem (e reverter ou pausar em caso de divergência), ou segurar novas operações até a ordem pendente liquidar — qual forma isso toma é uma decisão de desenho da Fase 2, não decidida aqui".

### O que já está medido — e o que não está

**É preciso ser direto aqui: nenhum cenário da simulação modela a assincronia.** Os 26 cenários usados neste material assumem execução instantânea ao preço de fechamento do dia, como o mock (que liquida de forma síncrona — por isso nenhum teste pega o problema). Não existe no repo um número para "quanto custa a assincronia". O que existe, documentado, é o seguinte:

**Os três modos de falha documentados (`docs/RISKS.md` §5, `WHITEPAPER.md` §10):**

1. **Vault mal-hedgeado precificando como hedgeado.** Entre a criação da ordem e a execução, o vault já precifica mints e resgates como se o short estivesse em 2x — DOWN é emitido/resgatado a um preço que a posição real não sustenta. Quem entra ou sai nessa janela transfere valor de/para os demais detentores.
2. **Falha silenciosa.** `adjustShort` retornar não significa que a posição mudou (preço passou do slippage máximo, colateral insuficiente, keeper nunca pegou a ordem). O próximo `_settle` continua calculando o NAV pela fórmula, então o vault pode ficar sub- ou sobre-hedgeado por várias operações sem nada na contabilidade sinalizar.
3. **Duplo ajuste.** Uma segunda operação com ordem pendente pode criar uma segunda ordem sobreposta e ajustar o short em dobro.

**Os números e fatos que cercam o problema (todos documentados, nenhum inventado):**

- Impacto de preço de até **~50 bps no BTC** (WHITEPAPER §10) — é a ordem de grandeza do "executar a outro preço", sem cenário que o meça.
- Taxa de keeper e swap USDC→wBTC: **não modeladas em lugar nenhum** — custo adicional, não zero (`simulation/README.md`, "Limitations"; relatório §7, "Limites"). **Nota (2026-12-10 20:36):** o swap passa a estar registrado como **TODO 11** em `contracts/adapters/GMXAdapter.sol` e em nota `@dev` de `settlePnl`/`settleFunding` em `contracts/interfaces/IPerpAdapter.sol` (o relatório §4.5 já o documentava, mas a interface e o adapter omitiam o passo); continua sem número e fora da simulação e do modelo de taxas — é passo de implementação a precificar na Fase 2, e pesa na Tese 4 porque é um segundo passo assíncrono depois da ordem de decrease.
- Slippage ou falha de execução: **não modelados** na simulação.
- **Front-running / MEV: não há nenhuma quantificação no repo.** Não existe número de MEV, de sandwich ou de extração por keeper nos arquivos. O risco documentado é o keeper executar depois, a outro preço — o que, no modelo do GMX (ordem visível antes da execução), expõe a ordem a quem vê a fila, mas o repo não mede isso e este material não vai inventar um número para isso. Se o responsável pelo projeto quiser um número, ele precisa ser medido fora do repo (dados de execução do GMX v2), não estimado aqui.
- **O atenuante documentado (Tese 14):** na Hyperliquid a ordem a mercado executa no mesmo bloco (~1s) contra o livro — a "assincronia" vira um atraso de um bloco, não uma espera aberta com falha silenciosa. A Tese 4 continua necessária, mas os modos de falha encolhem drasticamente. O preço é outro: sequenciador centralizado da Hyperliquid e ponte Arbitrum → Hyperliquid para o adapter.

### Fallback maker→taker (M4) — precificado em 2026-12-11

O desenho corrigido precifica a liquidação semanal como se todo fill fosse maker — mas a ordem limite só executa se o preço vier até ela. Num gap não há fill maker nenhum, e o vault fica mal-hedgeado exatamente no movimento que o ameaça. A política de execução passa a ser, por escrito: **maker primeiro, taker após gatilho pré-comprometido** (N minutos sem fill ou X% de movimento adverso adicional — os valores são decisão, ver pergunta 7 abaixo). O custo do fallback, a partir das taxas documentadas (maker 0,015%/lado, taker 0,045%/lado; aritmética direta, não cenário novo), por liquidação semanal:

| Fração das liquidações que caem para taker | Colateral USDC, short 1x (pacote §10) | Colateral wBTC, short 2x (desenho atual) |
|---|---|---|
| 0% (tudo maker) | 0,03%/liq → **−1,55%/ano** | 0,06%/liq → **−3,1%/ano** |
| 25% | 0,045%/liq → **−2,31%/ano** | 0,09%/liq → **−4,57%/ano** |
| 50% | 0,06%/liq → **−3,07%/ano** | 0,12%/liq → **−6,05%/ano** |
| 100% (tudo taker) | 0,09%/liq → **−4,57%/ano** | 0,18%/liq → **−8,94%/ano** |

Mesmo com metade das liquidações caindo para taker, o desenho corrigido continua ordens abaixo da liquidação diária a mercado (−48,2%/ano) — o fallback não devolve o problema da Tese 1. Mas o número de capa (−1,55% no pacote, −3,1% no desenho atual) é o caso de 0% de fallback: a partir de agora ele é o piso, não o valor esperado. Ressalva: a tabela precifica **só a diferença de taxa**. O erro de hedge durante o gap — o vault mal-hedgeado entre a ordem não executada e o fallback — continua sem número no repo; é o problema do limite de liquidação (C1), não de taxa, e é a Tese 7 que o ataca. O custo do fallback sai do NAV (é pago pelo vault, como toda liquidação); a pergunta 7 abaixo é sobre o gatilho, não sobre quem paga — o custo já é dos detentores por construção.
### Sem adapter Hyperliquid nem desenho de ponte (M7) — disposto em 2026-12-11

Verificado no repo: `contracts/adapters/` tem só `GMXAdapter.sol` (stub que reverte) e `MockPerpAdapter.sol` — não existe adapter Hyperliquid, nem stub. O atenuante da Tese 14 (~1 bloco) vale para a execução dentro da Hyperliquid; ele não cobre o caminho da margem: ponte da chain do vault para a L1 da venue, custódia da conta de margem lá, e a volta para pagar resgate em BTC. Se a ponte ou o sequenciador (centralizado) parar com um resgate pendente, hoje não há desenho de fallback — e o custo/latência da ponte não está em nenhum número do pacote §10 (−1,55%/ano é só execução, com a margem já posicionada). Leitura para a decisão: a pergunta 5 (venue) não é só taxa/funding/latência de execução; escolher Hyperliquid primeiro obriga, antes da Fase 2, (i) arquitetura de ponte e custódia da margem, (ii) fallback escrito para ponte/sequenciador parado, e (iii) pelo menos um stub de adapter para a interface ser revisável. A recomendação da Tese 4 não muda; o tamanho do trabalho se a venue for Hyperliquid é maior do que "Tese 4 leve" sugeria.

- **O que já existe e ajuda — com uma ressalva corrigida em 2026-12-10 06:36:** o papel de keeper já está implementado (`setKeeper`, owner only, `address(0)` revoga; em produção, o registro do Chainlink Automation ou o executor da Gelato). O keeper não move valor para si nem extrai fundos — mas a frase antiga ("um keeper comprometido só consegue disparar rebalanços extras, pagando o próprio gas") estava errada num ponto: **rebalanços extras não são grátis para o vault**. Verificado no código: `rebalance()` não checa `rebalanceNeeded()` (só o `performUpkeep` re-checa e reverte `UpkeepNotNeeded`), então o keeper pode chamá-lo a qualquer hora, quantas vezes quiser; cada chamada roda `_settle` + `adjustShort` e re-ancora o circuit breaker. No adapter real, a liquidação custa — até ~0,20–0,28% do NAV por liquidação completa no GMX (o mesmo número que fundamenta a Tese 1) — e esse custo sai do NAV, não do keeper; no mock a liquidação é grátis, por isso nenhum teste mede isso. E cada rebalanço do keeper limpa um circuit breaker disparado (depósitos bloqueados por uma alta >15% voltam a ser possíveis) sem ação do owner. Ver a subseção "Lacuna do keeper" abaixo — **fechada localmente em 2026-12-12** (guard implementado e testado; esta ressalva descreve o estado anterior). O gatilho de rebalanço por desvio (5%) também já existe.

### Lacuna do keeper: `rebalance()` sem checagem de necessidade (documentada 2026-12-10; FECHADA localmente em 2026-12-12)

Verificado no código (`contracts/BTCDownVault.sol`): `rebalance()` só checa quem chama (`NotKeeperOrOwner`) e executa `_rebalance()` direto — **não checa `rebalanceNeeded()`**. Já `performUpkeep()` re-checa e reverte `UpkeepNotNeeded()` quando não há necessidade. Assimetria real, não intenção documentada: os testes chamam `rebalance()` livremente (inclusive duas vezes seguidas), então a checagem nunca foi exigida em lugar nenhum. Duas consequências, ambas fora do alcance dos testes porque o mock liquida de graça:

1. **Rebalanço extra custa NAV, não só gas do keeper.** Cada chamada roda `_settle` (que chama `settlePnl`) + `adjustShort`. No modelo de custos do próprio projeto, uma liquidação completa custa ~0,20–0,28% do NAV no GMX (0,18% taker / 0,06% maker na Hyperliquid) — pago pelo vault, não pelo keeper. Dez rebalanços extras de um keeper comprometido custariam até ~2,0–2,8% do NAV no GMX. Ressalva honesta: o teto vale se a liquidação for completa, como o modelo assume; se o adapter real liquidar só o delta do PnL, o custo por chamada é menor — o valor exato depende da implementação do `settlePnl` real, ainda não escrita. O que é certo é que não é zero, como a frase antiga sugeria. **Corrigido em 2026-12-10 12:36:** os valores 0,16–0,24% / 1,6–2,4% usavam as taxas antigas do GMX (0,04–0,06%/lado, auditoria de 2026-12-08); com as taxas atuais (0,05–0,07%/lado, C3) são 0,20–0,28% / 2,0–2,8%.
2. **Rebalanço do keeper limpa o circuit breaker.** `_rebalance()` faz `circuitBreakerReferencePrice = price` sem condição — um rebalanço do keeper re-ancora o breaker e reabilita depósitos bloqueados por uma alta >15%, sem ação do owner. O whitepaper e a arquitetura já dizem que "só um rebalanço re-ancora o breaker"; o que não estava dito é que o keeper pode fazê-lo sozinho, inclusive durante a alta que disparou o breaker.

Na rodada de 2026-12-10 o comportamento do contrato não foi mudado — só a documentação parou de vender o keeper como custo zero. **Atualização 2026-12-12 (rodada extraordinária "adiantar todos os projetos", local, sem upload): a lacuna foi fechada no contrato**, na forma recomendada na pergunta 6 abaixo, com uma diferença registrada: (i) keeper não-owner só chama `rebalance()` com `rebalanceNeeded()` verdadeiro (senão `UpkeepNotNeeded`, a mesma checagem do `performUpkeep`) — 10 chamadas forçadas seguidas revertem todas e liquidam zero, contra até ~2,0–2,8% do NAV no modelo de custo; o owner continua livre, inclusive em vault vazio; (ii) rebalanço do keeper **não** re-ancora circuit breaker disparado por nenhuma das duas portas (`rebalance()`/`performUpkeep`) — só o owner limpa o breaker — mas o keeper continua liquidando e redimensionando o hedge durante o movimento (+16%: NAV US$ 75.600, short US$ 151.200, âncora parada em US$ 90 mil, depósito ainda bloqueado até o owner re-ancorar em US$ 104.400); sem disparo, o keeper re-ancora na cadência normal (+6%: âncora US$ 95.400), para deriva lenta não disparar o breaker contra âncora velha. A recomendação original dizia "re-ancoragem pelo keeper só via `performUpkeep`"; a forma implementada é mais estrita (keeper nunca limpa breaker disparado), porque o `performUpkeep` também é chamável pelo keeper comprometido. 7 testes de regressão novos; suíte 131 → **138 passed, 0 failed, 1 skipped**; `forge fmt --check` limpo; simulação inalterada (exit 0). **Isto não decide a Tese 4** (reconciliação do nocional, forma, tolerância, venue seguem pendentes) nem as Teses 1/2/7 — fecha só a falha de segurança/economia do keeper, e é reversível se você preferir a forma antiga ou a intermediária.

### Trade-off

| | Sem Tese 4 (como está) | Com Tese 4 (reconciliação) |
|---|---|---|
| Custo | Zero em contrato; o custo aparece como erro de hedge pago pelos detentores | Leituras de `shortNotionalUsd()` antes de cada operação + reverts em divergência (gas de transações revertidas pago pelo usuário; operações travadas enquanto houver ordem pendente) |
| Risco de execução | Falha silenciosa; duplo ajuste; mint/resgate a preço sem lastro | Falha vira estado explícito; operação sobre posição desconhecida não acontece |
| Front-running / MEV | Exposição total e sem medição: ordem criada on-chain, executada depois, a preço desconhecido | Não elimina o MEV (a ordem continua visível antes de executar no GMX); só impede que o vault opere sobre o resultado errado. A redução real do MEV vem da Tese 14 (Hyperliquid, ~1s), não da Tese 4 |
| Complexidade | Nenhuma (é o estado atual) | Média — nova lógica de estado (pendente / divergente / reconciliado), tolerância a calibrar, testes de fork |
| O que muda para o usuário | Mint/resgate sempre "funcionam" — mesmo quando o hedge não existe | Mint/resgate podem **reverter ou pausar** quando o nocional real diverge do alvo; em stress, o usuário pode ficar temporariamente sem conseguir entrar/sair por mint (o resgate nunca é bloqueado pelo circuit breaker, mas uma trava de ordem pendente precisaria preservar a saída — ver decisão 3 abaixo) |
| Dependência | — | Sem ela, as Teses 1 e 3 operam sobre um hedge que pode não existir (relatório §5, Tese 4). É pré-requisito da testnet (§9: testnet viável **após** as Teses 1, 3 e 4) |

### Recomendação: aprovar a Tese 4

Aprovar a **reconciliação do nocional como desenho obrigatório do adapter real**, na forma escrita no relatório: ler `shortNotionalUsd()` antes de cada mint/redeem, travar novas operações com ordem pendente e transformar falha de execução em estado explícito. O motivo: os três modos de falha não são degradação de performance — são o vault precificando um hedge inexistente, e isso é incorreção contábil, não custo. Nenhum número de taxa ou funding compensa um NAV calculado sobre uma posição que não existe, e a simulação inteira (cenários 1–26) assume que a posição existe. Sem a Tese 4, a testnet mediria um modelo que não existe na perp real (relatório §9).

Duas qualificações:

1. **A Tese 4 mitiga o dano, não a causa.** A causa é o modelo de execução do GMX (criar ordem → keeper executa depois). Se a venue for Hyperliquid (Tese 14), a assincronia encolhe para ~1 bloco e a reconciliação vira uma checagem barata em vez de um mecanismo de sobrevivência. Por isso a decisão da Tese 4 anda junto com a escolha de venue (Tese 5/14) — decidir o mecanismo sem decidir a venue é dimensionar a solução para o pior caso sem saber se ele existe.
2. **O que não está quantificado continua não quantificado.** Keeper fee, MEV/front-running e impacto de preço real não têm número no repo. A aprovação da Tese 4 não deve ser lida como "o problema da assincronia está precificado" — está contido, não precificado. Medir execução real no GMX v2 (latência keeper, slippage realizado) é trabalho de Fase 2, antes de qualquer mainnet.

### O que o responsável pelo projeto precisa decidir (Tese 4)

1. **Aprova a reconciliação do nocional como obrigatória no adapter real?** (Recomendação: sim.)
2. **Qual a forma?** (a) reconciliar antes de cada operação e reverter em divergência; (b) reconciliar e pausar o vault em divergência; (c) segurar novas operações até a ordem pendente liquidar. (Recomendação: (a) como regra, com (c) para o caso de ordem pendente — reverter é mais barato que pausar, e pausar trava até o resgate.)
3. **A trava de ordem pendente pode bloquear resgate?** O resgate nunca é bloqueado pelo circuit breaker hoje; decidir se a trava de pendência preserva a saída do usuário (recomendação: sim — travar mint e rebalanço, nunca resgate — ou a trava vira armadilha de liquidez).
4. **Qual a tolerância de divergência?** O relatório sugere 2% como exemplo — confirmar 2% ou fixar outro valor (é um parâmetro, não uma tese, mas precisa ser fixado antes da implementação).
5. **Venue junto:** GMX primeiro (assincronia plena, Tese 4 pesada) ou Hyperliquid primeiro (Tese 14, assincronia de ~1 bloco, Tese 4 leve)? Esta decisão muda o tamanho do trabalho da Tese 4.
6. **Lacuna do keeper (2026-12-10; implementada localmente em 2026-12-12 — confirmar ou reverter):** o guard foi aplicado como descrito na subseção "Lacuna do keeper" acima (keeper só com necessidade; breaker disparado só o owner limpa; hedge do keeper nunca bloqueado). Resta você ratificar a forma mais estrita ou pedir a intermediária (keeper re-ancora via `performUpkeep`) ou a antiga. Não é mais pré-requisito da decisão da Tese 4.
7. **Gatilho do fallback maker→taker (M4, novo, 2026-12-11):** depois de quanto tempo sem fill (N minutos) ou de quanto movimento adverso adicional (X%) a ordem limite vira ordem a mercado? O gatilho precisa ser pré-comprometido antes da implementação — decidido no stress, ele vira discricionário. O custo do fallback já está precificado (tabela acima: de −1,55%/ano a −4,57%/ano no pacote, de −3,1%/ano a −8,94%/ano no desenho atual, conforme a fração que cai para taker); o que falta decidir é só o gatilho. (Recomendação: fixar os dois gatilhos — tempo e movimento — e registrar qual deles disparou em cada fallback, para medir a fração real depois.)
8. **Ponte e custódia se a venue for Hyperliquid (M7, novo, 2026-12-11):** aceita que aprovar o pacote §10 inclui desenhar ponte + custódia da conta de margem + fallback para ponte/sequenciador parado antes da Fase 2, com esses custos fora do −1,55%/ano até serem medidos? (Recomendação: sim — sem esse desenho, a comparação GMX vs Hyperliquid compara execução de um lado com execução+infraestrutura do outro.)

---

## Tese 7 — Desalavancagem parcial (reduzir a exposição gradualmente em vez de liquidar tudo de uma vez)

### O que é

Medir a margem de manutenção real da venue escolhida e manter um buffer; e, **quando o NAV cair abaixo de um limiar (ex.: 25% do inicial), reduzir o short de 2x para ~1,5x o NAV** — aceitando um desvio temporário do alvo −1x para não zerar. O relatório é explícito: "Isso muda a promessa do produto: o token deixaria de ser exatamente −1x perto do zero para sobreviver. **Requer decisão do responsável pelo projeto** — é mudança de tese, não de implementação." A revisão adversarial diz o mesmo de outro ângulo: ou se adiciona a desalavancagem (Tese 7, hoje não decidida), ou se aceita o token como um instrumento a "~+50% de distância do zero".

### Os números já medidos (o problema que a Tese 7 ataca)

O limite de liquidação do short é **~+50% por período de rebalanço** (margem em dólar nas duas venues candidatas; modelo otimista — margem de manutenção e taxas puxam-no um pouco para baixo). Medido nos cenários 20–22 (execução confirmada em 2026-12-09):

| Cenário | Movimento do BTC em 1 período | NAV bruto (modelo) | NAV LIQ (perp real) |
|---|---|---|---|
| 20 — dia de +50% | +50% | US$ 45.000 (DOWN US$ 50, resgate 0,3333 BTC) | **US$ 0 — liquidado, vault terminal** |
| 22 — dia de +45% | +45% | US$ 49.500 (DOWN US$ 55, resgate 0,3793 BTC) | US$ 49.500 — sobrevive com 10% da margem de folga |
| 21 — +60%/dia × 2 dias | +60%, +60% | US$ 36.000 no dia 1, US$ 14.400 no dia 2 (−84%) | **US$ 0 desde o dia 1** — os −84% são ficção; a perda real é −100% no dia 1 |
| (Adendo, sem cenário próprio) | +60% espalhado em 2 dias (+25,2% e depois +27,8%; 1,252 × 1,278 = +60,01% no total) | US$ 48.605,04 | Sobrevive — nenhum dia cruza +50% |

A lição dos cenários 20 e 22 juntos: **cinco pontos de alta separam manter 55% do NAV de não manter nada** — o limite é um penhasco, não uma ladeira. E o cenário 5 (+60%/dia) mostra que o rebalanço diário não salva: o primeiro dia já cruza o limite. O limite é por período, não por movimento total — uma alta espalhada sobrevive, uma alta concentrada mata.

**O que nenhum cenário mede:** **não existe cenário simulando a desalavancagem parcial.** Os cenários 20–22 medem o penhasco; nenhum mede o que acontece depois de reduzir o short para 1,5x. Os números abaixo são **aritmética direta da fórmula documentada do modelo** (`NAV(P) = NAV0 · (s + (1 − s) · P/P0)`, exposição líquida `1 − s`, documentada em `simulate.py` e no `simulation/README.md`), **não resultados de simulação** — estão marcados como tal para não serem confundidos com cenários.

### A aritmética da desalavancagem (fórmula documentada, não cenário simulado)

Com o short reduzido de 2x para **1,5x** o NAV, a exposição líquida passa de −1x para **−0,5x** e o limite de liquidação passa de +50% para **+66,7%** por período (1/1,5 — a perda de 1,5x o movimento zera a margem a +66,7%).

Exemplo trabalhado a partir do cenário 22 (NAV US$ 49.500 após um dia de +45%, margem com 10% de folga). Se, nesse ponto, o short já estivesse em 1,5x, um novo dia de +50%:

- **Com short 2x (sem Tese 7):** perda de 2 × 50% = 100% da margem → **liquidação, NAV US$ 0**.
- **Com short 1,5x (com Tese 7):** o NAV cai 0,5 × 50% = 25% → **NAV US$ 37.125, DOWN US$ 41,25** — sobrevive, com o short ainda vivo para o dia seguinte.

O preço da sobrevivência, na mesma aritmética: um dia de **−50%** do BTC com short 1,5x rende **+25%** ao NAV em vez de +50% — o detentor abre mão de metade do ganho no dia em que o token mais pagaria. E dois efeitos secundários, também aritméticos: funding e custos de liquidação escalam com o nocional, então a 1,5x eles caem ~25% (o nocional é 1,5x o NAV em vez de 2x); e o decaimento lateral muda de sinal parcial — a −0,5x o token ainda decai em mercado lateral volátil, mas menos (o decaimento escala com o quadrado da exposição: a −0,5x, cada ciclo de 2 dias a ±5% multiplica o NAV por ~0,9982 em vez de 0,99524 — conta da mesma fórmula, não cenário).

**Ressalva sobre o exemplo acima — o gatilho de 25% não teria disparado ali.** No ponto de partida do exemplo (NAV US$ 49.500, **55% do inicial**), o limiar de exemplo do relatório (NAV abaixo de 25% do inicial, US$ 22.500) **não** teria disparado — o short ainda estaria em 2x. Ou seja: com o limiar de 25%, a sequência dia de +45% seguido de dia de +50% **ainda liquida o vault**; o exemplo só vale se o gatilho já tivesse disparado por outro motivo. O gatilho de 25% só protege depois de o NAV já ter caído 75% — o que, sem nenhum dia cruzar +50%, exige uma sequência de altas moderadas com rebalanços no meio (ex.: quatro dias seguidos de +30% levam o NAV a ~24% do inicial: 0,7⁴ = 0,2401). Consequência para a decisão: o limiar não é detalhe — um limiar mais alto (ex.: 50%) dispara mais cedo e cobre mais sequências, mas mantém o token mais tempo em −0,5x e sacrifica mais ganho na queda; um limiar mais baixo protege menos sequências. A pergunta 2 abaixo precisa ser decidida com isso em vista.

**O que a aritmética não responde (e só a medição da venue responde):** qual é a margem de manutenção real (o "+50% otimista" vira quanto na prática — +48%? +45%?), qual buffer é suficiente, e a que distância do penhasco o gatilho deve disparar. O primeiro passo da própria Tese 7 é medir isso — e ainda não foi medido.

### Trade-off

| | Sem Tese 7 (manter −1x exato até o fim) | Com Tese 7 (desalavancar perto do zero) |
|---|---|---|
| Sobrevivência | Um dia de +50% zera o vault (cenário 20); +60% no dia 1 também (cenário 21) | Sobrevive a +50% e até +66,7% por período, se o gatilho disparar a tempo |
| Promessa do produto | −1x exato, sempre — até zerar | −1x longe do zero; **−0,5x perto do zero** — o token deixa de ser o que promete no momento em que o detentor mais precisa dele |
| Ganho na queda | Integral (+50% no dia de −50% do BTC) | Cortado pela metade enquanto desalavancado (+25% no mesmo dia) |
| Custo/funding | Nocional 2x sempre | Nocional menor (~25% menos custo e funding enquanto desalavancado) |
| Complexidade | Nenhuma | Média — gatilho (limiar de NAV), alvo (1,5x?), regra de volta a 2x, buffer de margem; e o gatilho precisa disparar *antes* do movimento fatal, não depois |
| Risco novo | Nenhum — o risco é o penhasco conhecido | **Gatilho tardio não salva nada** (se o NAV já caiu 75% num único dia, o short já foi liquidado — a desalavancagem só protege contra o *próximo* movimento); e a regra de volta a 2x pode re-alavancar no pior momento |
| Interação com Tese 11 | — | **Com colateral USDC (short 1x), o limite já é ~+100% por período** — a Tese 7 vira quase desnecessária. É outra razão para decidir o pacote §10 antes desta tese |

### Recomendação: aprovar a desalavancagem parcial, com regra escrita

Aprovar a Tese 7 como **mecanismo de sobrevivência com regra escrita e divulgada**, não como ajuste discricionário. O motivo: sem ela, o produto tem um modo de morte de um único dia — +50% num período — que não depende de erro de ninguém, só de o BTC subir depressa. Um token que promete −1x e morre no primeiro dia de euforia do mercado não é um direcional de curto prazo, é uma aposta com data de validade escondida. A troca é real (o token rende metade perto do zero e deixa de ser exatamente −1x), mas é uma troca *declarada*: o detentor sabe que, abaixo do limiar, está segurando um −0,5x que sobrevive, em vez de um −1x que pode zerar.

Condições que acompanham a recomendação (todas precisam constar da decisão, não ficar para depois):

1. **O gatilho é o NAV, não o preço.** O limiar do relatório é NAV abaixo de 25% do inicial (exemplo — confirmar o número). Um gatilho por preço do BTC chega tarde demais: o movimento que mata acontece dentro de um período.
2. **A regra de volta precisa existir no mesmo documento.** Sem regra de re-alavancagem (quando voltar a 2x — NAV recuperado acima de quanto? após quantos períodos?), o token pode ficar preso em −0,5x para sempre, ou voltar a 2x no dia anterior a outra alta.
3. **Medir a margem de manutenção antes de fixar o buffer.** O "+50% otimista" não basta para dimensionar o gatilho — é o primeiro passo de implementação da própria tese.
4. **Divulgar a mudança de promessa.** Whitepaper e README precisam dizer, com o número, que abaixo do limiar o token é −0,5x (ou o alvo que for fixado) — não é detalhe de implementação, é a tese do produto.

A alternativa honesta, se o responsável pelo projeto preferir não aprovar: **rejeitar a Tese 7 e aceitar o token como instrumento a ~+50% de distância do zero** — com essa frase escrita no whitepaper e no README, para que ninguém descubra o penhasco no dia em que cair dele. O que não dá para fazer é manter o −1x exato *e* fingir que o penhasco não existe: os cenários 20–22 já mediram que ele existe.

### O que o responsável pelo projeto precisa decidir (Tese 7)

1. **Aprova a desalavancagem parcial?** (Recomendação: sim, com regra escrita.) Ou rejeita e aceita o token como instrumento a ~+50% do zero, com isso declarado?
2. **Qual o limiar?** NAV abaixo de 25% do inicial (exemplo do relatório) ou outro valor? Ver a ressalva acima: com 25%, a sequência +45% → +50% ainda liquida o vault — o limiar define quantas sequências a tese cobre, não só quando ela dispara.
3. **Qual o alvo desalavancado?** Short de ~1,5x o NAV (exemplo do relatório) ou outro (1,25x? 1x?) — lembrando que o alvo define o novo limite de liquidação (+66,7% a 1,5x; +80% a 1,25x; +100% a 1x) e o quanto do ganho na queda se abre mão.
4. **Qual a regra de volta a 2x?** (Sem ela, não aprovar — ver condição 2 acima.)
5. **Aceita a mudança na promessa do produto?** O token deixa de ser exatamente −1x perto do zero — isso precisa ir para o whitepaper e o README com o número.

---

## Tese 15 — Inverso via puts compradas de BTC (tese radical, integrada 2026-12-11)

**Fonte:** `teses-radicais/T15_opcoes-puts.md` + `simulation/sim_t15_puts.py` (Black-Scholes, stdlib only, todos os self-checks passam). **Números verificados nesta rodada rodando o script** — todos os valores abaixo batem com `simulation/results_t15_puts.csv` regenerado; o cenário 27 da simulação principal (`simulate.py`) cruza os mesmos números como referência. Não é decisão tomada: é material preparado para o responsável pelo projeto decidir.

### O que é

Trocar o short perpétuo 2x por puts compradas de BTC: o vault segura BTC e compra puts bem dentro do dinheiro (strike 1,33x o spot no roll, vencimento 30 dias, IV 60%, spread 50 bps sobre o prêmio), com delta total de −1x, re-hedgeado diariamente. Não há funding (nada é vendido a descoberto), não há liquidação (o pior caso de uma put comprada é perder o prêmio) e não há execução assíncrona de keeper (comprar uma put é uma única negociação). A variante ATM (T15-A) foi medida e **rejeitada**: −94,04%/ano no ano lateral e +11,43% no dia de +50% (ganha na alta — o oposto da promessa).

### Os números já medidos (caso base T15-B, puts deep ITM)

| Caminho | NAV T15 | Perp bruto | Perp líquido | Resgate T15 |
|---|---|---|---|---|
| BTC −50% em 1 dia | US$ 137.493,93 (+52,77%) | US$ 135.000 | US$ 134.757 | 3,0554 BTC |
| BTC +50% em 1 dia | US$ 68.740,38 (−23,62%) | US$ 45.000 (LIQ 0) | US$ 44.919 | 0,5092 BTC |
| BTC +100% em 1 dia | US$ 85.591,64 (−4,90%) | US$ 0 | US$ 0 | 0,4755 BTC |
| Lateral ±2%, 365 dias | US$ 71.411,02 (−20,65%/ano) | US$ 79.553,25 | US$ 41.216,33 | 0,8093 BTC |
| Plano, 365 dias | US$ 79.981,91 (−11,13%/ano) | US$ 90.000 | US$ 46.628,77 | 0,8887 BTC |
| Queda −10%/dia, 10 dias | US$ 231.620,30 (+157,36%) | US$ 233.436,82 | US$ 229.268,83 | 7,3809 BTC |

Custo do ano lateral: theta −US$ 7.073,19 (−7,86%), gamma +US$ 2.888,43 (+3,21%), execução −US$ 4.331,24 (−4,81%) — P&L líquido do hedge −US$ 8.516,00 (−9,46% do NAV); o resto do arrasto de −20,65% é o decaimento direcional, o mesmo que o perp bruto mostra (−11,61%). Sensibilidades no mesmo ano lateral: IV 45% → −16,87%/ano; IV 80% (o DVOL 30D ao vivo estava ~73% em 2026-12-11) → −33,23%/ano; spread zero → −17,07%/ano; spread 100 bps → −24,08%/ano; strike 1,50x → −18,41%/ano; vencimento 90 dias → −24,54%/ano (pior, não melhor — a put de 90 dias carrega US$ 2.734,16 de valor temporal, 7,8x os US$ 348,57 da de 30 dias).

### Trade-off

**O que resolve:** o penhasco de liquidação (C1) desaparece — o vault sobrevive a +50%, +60%/dia e +100% com NAV US$ 68.740 / US$ 55.589 / US$ 85.592, onde o perp zera. Some a exposição a funding (sem M2) e a execução assíncrona (Tese 4) encolhe para uma única negociação. A liquidação preguiçosa (Tese 1) vira desnecessária: não há liquidação diária para adiar.

**O que quebra:** a promessa de −1x nas altas fortes. −23,62% em vez de −50% no dia de +50%; −4,90% em vez de −100% no dia de +100%. O token é −1x em quedas e movimentos pequenos e progressivamente menos inverso conforme o BTC sobe — a convexidade que salva o vault é o erro de rastreamento. E o custo: −20,65%/ano no ano lateral é muito melhor que a liquidação diária do perp (−54,20%/ano) e muito pior que o pacote §10 (~−7,6%/ano), que mantém o −1x exato e já dobra o limite de liquidação para ~+100%.

**Limite honesto que decide se é construtível:** não existe mercado líquido de opções de BTC on-chain. O open interest total de opções de BTC é ~US$ 29,5B e a Deribit detém ~73–78% dele; as opções on-chain movimentaram ~US$ 5B de nocional em setembro/2026 (~7% do volume da Deribit). Na Deribit o vault precisa de conta off-chain, chaves de API e custódia — um contrato inteligente não segura uma conta Deribit — ou seja, um executor confiável, passo de centralização que o desenho GMX evita. Além disso o NAV passa a depender do mark price das opções (segundo feed de preço, com a divergência mark-vs-spot do M5 voltando numa forma nova), e o spread de 50 bps sobre strikes deep ITM é uma hipótese, não uma cotação.

### Recomendação: não decidir a T15 isolada — decidir contra o pacote §10, e só depois da pergunta do produto

A T15 só tem vantagem sobre o pacote §10 em dois pontos: sobreviver a movimentos além de +100% por período e não ter exposição a funding. Em custo (−20,65% vs ~−7,6%/ano) e em fidelidade à promessa (−1x exato vs −0,5x no dia de +50%) ela perde. **Se o pacote §10 for aceito, a T15 é um jeito mais caro de comprar a mesma sobrevivência** — e a decisão racional é arquivá-la como alternativa documentada, não implementá-la. Se o pacote for recusado, a T15 continua sendo a única alternativa medida que elimina o penhasco sem depender da Tese 7 — mas aí a pergunta do produto vem primeiro (abaixo), antes de qualquer trabalho de venue.

### O que o responsável pelo projeto precisa decidir (Tese 15)

1. **Aceita a mudança na promessa?** A T15 é −1x em movimentos pequenos e quedas, ~−0,5x no dia de +50% e ~−0,05x no dia de +100%. Isso ainda é o DOWN — um token inverso com piso embutido — ou precisa de outra promessa e outro nome para o comportamento? Decisão de produto, antes de qualquer trabalho de venue.
2. **Qual venue, se avançar?** Deribit (profunda, centralizada, exige executor off-chain com chaves e custódia) vs on-chain (Derive/Aevo — fina, ~7% do volume da Deribit) vs esperar por liquidez on-chain que não existe hoje. Sem essa decisão não há adapter para escrever — o desenho perp ao menos tem GMX e Hyperliquid.
3. **T15 contra o pacote §10, não isolada.** Se o pacote for aceito, a T15 perde em custo e em fidelidade — arquivar ou manter como alternativa? Se o pacote for recusado, a T15 vira a defesa restante contra o penhasco além da Tese 7?
4. **Se avançar:** medir o spread real de strikes deep ITM e a estrutura a termo do DVOL antes de dimensionar qualquer coisa; rodar o modelo em história real de BTC 2020–2026 (M9 aplica aqui também — nada da T15 tocou uma série real de preços); e escrever a regra de re-strike (banda, máximo de rolls por período, o que acontece se um roll falhar) como política pré-comprometida, não como decisão discricionária.

---

## Tese 16 — Inverso via DLC peer-to-peer (tese radical, integrada 2026-12-11)

**Fonte:** `teses-radicais/T16_dlc-p2p.md` + `simulation/sim_t16_dlc.py` (stdlib only, todos os self-checks passam, exemplo de referência reproduzido exatamente dentro do alcance coberto). **Números verificados nesta rodada rodando o script** — todos os valores abaixo batem com `simulation/results_t16_dlc.csv` regenerado; o cenário 28 da simulação principal (`simulate.py`) cruza os mesmos números como referência. Não é decisão tomada: é material preparado para o responsável pelo projeto decidir.

### O que é

Trocar o short perpétuo 2x por um contrato DLC com um provedor de hedge: o vault trava BTC real com o provedor numa multisig Taproot 2-de-2 no Bitcoin, os dois lados pré-assinam as transações de pagamento (CETs) para cada desfecho de preço, e um oráculo liquida pelo preço no vencimento (7 dias). Não há venue, funding, margem, liquidação por keeper, execução assíncrona nem taxa de empréstimo — o custo vira um prêmio pago ao provedor (precedente do Satoshi Dollar: 1–8% ao ano, padrão 3%) e o ganho na queda fica limitado ao colateral travado. O oráculo é o conjunto 5-de-7 FROST sobre TWAP de 1 hora do Satoshi Dollar, reutilizado — só a função de pagamento é nova (inverso em vez de peg em dólar).

### Os números já medidos (caso base: vault trava 1 BTC, provedor trava 2 BTC, perna de 7 dias)

| Caminho | NAV DLC (2x) | Modelo diário | Perp LIQ | Leitura |
|---|---|---|---|---|
| BTC −50% em 1 dia | US$ 135.000 | US$ 135.000 | US$ 135.000 | Dentro do alcance coberto, reproduz o modelo exatamente |
| BTC +50% em 1 dia | US$ 45.000 | US$ 45.000 | US$ 0 | **O penhasco C1 some** — o vault sobrevive ao dia que zera o perp |
| Lateral ±10%, 10 dias | US$ 88.363,64 (−1,82%) | US$ 82.110,34 (−8,77%) | US$ 82.110,34 | Menos reancoragens, menos decaimento |
| Queda −10%/dia, 10 dias | US$ 164.137,15 (+82,37%) | US$ 233.436,82 (+159,37%) | US$ 233.436,82 | Ganho no crash menor: teto do colateral (~US$ 9.930) + composição semanal (~75% do NAV do modelo) |
| BTC +60%/dia x2 | US$ 0 | US$ 14.400 | US$ 0 | **Morre do mesmo jeito** — o limite de morte vira +100% na semana, não some |
| BTC +100% em 1 dia | US$ 0 | US$ 0 | US$ 0 | O zero do próprio modelo |

Cobertura vs colateral do provedor (vault trava 1 BTC): C_p = 2 BTC cobre −50% na semana (a maior queda diária de BTC desde 2014 foi −37,2%, 12 mar 2020); C_p = 4 BTC cobre −66,7%; C_p = 6,44 BTC cobre −76,3%. Cobertura se compra com capital travado do provedor, e o prêmio escala junto.

Custo anual do prêmio (prêmio sobre o colateral travado + US$ 520/ano de taxas on-chain, 0,58% do NAV): a 3% APY (padrão SATD), C_p = 2 → **−6,58%/ano**; a 1% → −2,58%/ano; a 8% → −16,58%/ano. Breakeven contra o pacote §10 (líquido +9,65%/ano antes do decaimento, com funding de 2026 a +11,2%/ano): **−5,11% APY** — o provedor teria de PAGAR ao vault 5,1%/ano para o DLC empatar com o pacote em carry. Num ano de funding negativo (−5%/ano no nocional, pacote líquido −6,55%/ano), o DLC a 3% empata. **O caso do DLC não é carry; é sobrevivência e independência de regime.** O carry dele é ~−6,6%/ano em qualquer regime de funding; o do pacote é −1,55% mais funding, que foi +11,2% em 2026 e pode ficar negativo.

Provedor (Monte Carlo, 200.000 sorteios, vol anual 50%, trava 2 BTC): com drift zero, retorno médio ~−0,01%/semana — o prêmio é o que paga o provedor pelo travamento e pela cauda de perda total, não o payoff esperado em si. Com drift de +50%/ano, espera ~+1,93%/semana — é por isso que um comprado aceita o negócio. Uma semana de −50% (teto acionado) é evento de ~0,00% a 50% de vol.

Estresse de oráculo (uma atestação errada, C_p = 2 BTC): move o ganho inteiro do hedge de um lado para o outro — até 2 BTC (US$ 90.000 a US$ 180.000 conforme o caso). O limiar 5-de-7 mitiga um oráculo ruim, não um conjunto comprometido. Se o oráculo não atestar, o caminho de reembolso devolve os fundos (vencimento + 48h) e o vault fica sem hedge até montar um novo DLC — sem perda de fundos, mas com uma semana morta.

Falha de roll (sem provedor no dia 7): o vault fica comprado em BTC (+1x) em vez de inverso (−1x) até achar outro provedor. No caminho lateral o custo é US$ 14.727,27; no caminho de crash, **US$ 34.996,98 perdidos exatamente na semana em que o token deveria ganhar**.

### Trade-off

**O que resolve:** o penhasco de liquidação de +50% (C1) desaparece — o vault só morre a +100% dentro de uma perna, o zero do próprio modelo. Some o funding (sem M2) e a execução assíncrona (Tese 4) some junto: a liquidação é uma atestação na data, não uma ordem. E é o único desenho que mantém a identidade "lastreado em BTC" enquanto remove o penhasco: a T11 compra o mesmo com colateral USDC. O resgate é em BTC nativo, sem swap — e o decaimento lateral cai de −8,77% para −1,82% em 10 dias.

**O que quebra:** o ganho no crash é menor e mais lento (US$ 164.137 vs US$ 233.437 no S4 — o teto e a composição semanal custam juntos ~30% do NAV do modelo), o carry é fixo em ~−6,6%/ano em qualquer regime (o pacote ganha +9,65%/ano quando o funding é positivo, como em 2026), e o desenho depende de existir um provedor — que hoje não existe como mercado profundo. Mint/resgate viram lote semanal (ou buffer de liquidez, ou fechamento antecipado com spread de 25–100 bps, hipótese não verificada). O gatilho de roll de ±30% só funciona quando o provedor está ganhando (preço subindo); quando ele está perdendo, ele trava até o vencimento — e é justamente no crash que o vault precisa do roll. E o S5 mata o DLC do mesmo jeito que o perp: dois dias de +60% dentro de uma semana zeram os dois.

**Limite honesto que decide se é construtível:** não há mercado de provedores de DLC hoje. O prêmio é parâmetro (1–8% APY, precedente SATD), não cotação. Se os provedores fizerem hedge no perp, o funding reentra pelo prêmio — o DLC só escapa de verdade do mercado de perp se os provedores forem comprados naturais, sem hedge. Além disso o lado do vault precisa de um operador off-chain (um contrato EVM não segura chave Bitcoin) — dependência de liveness, não de custódia, mas que precisa de um conjunto com limiar (ex.: 3-de-5 keepers com FROST), infraestrutura nova. E a lição do projeto irmão: a revisão adversarial do Satoshi Dollar achou o provedor de hedge ruinoso pelos próprios dados do SATD (queda de −30% custa ao provedor 60% da posição do vault por roll). Os desenhos diferem (SATD tem colateral simétrico e peg em dólar; a T16 tem colateral assimétrico e payoff inverso), então o número não transfere — mas a lição transfere: **a economia do provedor decide se o mercado existe**, e ela precisa ser verificada com um provedor real, não assumida. M9 aplica aqui também — nada da T16 tocou uma série real de preços.

### Recomendação: não decidir a T16 isolada — decidir contra o pacote §10, junto com ele, e só depois da pergunta do provedor

A T16 é uma alternativa ao pacote §10 (USDC + lote semanal + Hyperliquid maker), não um complemento: compra a mesma correção do penhasco com BTC nativo em vez de USDC, a um prêmio fixo em vez de renda de funding. Em carry (−6,58% vs +9,65%/ano no regime de 2026) ela perde; em fidelidade à promessa ela ganha — mantém o −1x exato dentro do alcance coberto, onde a T15 vira −0,5x. **Se o pacote §10 for aceito, a T16 só se justifica se o responsável pelo projeto pesar a identidade "lastreado em BTC nativo" acima de ~16 pontos percentuais de carry por ano** — e aí a pergunta do provedor vem primeiro, porque sem provedor não há DLC. Se o pacote for recusado, a T16 vira a defesa restante contra o penhasco além da Tese 7 — mas com o ganho no crash cortado e o roll como ponto único de falha. O portão da Fase 2 (pacote primeiro, depois Teses 1, 4 e 7) deve decidir a T16 junto com o pacote, não depois dele.

### O que o responsável pelo projeto precisa decidir (Tese 16)

1. **T16 contra o pacote §10, não isolada.** Se o pacote for aceito, a identidade BTC nativo vale ~16 pontos de carry por ano? Se for recusado, a T16 vira a defesa contra o penhasco — aceitando o ganho no crash menor (US$ 164.137 vs US$ 233.437) e o roll semanal como ponto de falha?
2. **Qual o orçamento de prêmio?** Até quantos % APY sobre o colateral do provedor o vault pode pagar (a simulação usa o intervalo SATD de 1–8%, padrão 3%)? Acima de ~5% APY o DLC perde para o pacote até num ano de funding ruim.
3. **Aceita o lote semanal de mint/resgate como cadência natural?** (Ou financiar um buffer de liquidez, ou aceitar o spread de fechamento antecipado.) O hedge só liquida semanalmente; entrada e saída instantâneas não são grátis neste desenho.
4. **Autoriza um protótipo Signet de uma perna de DLC?** (Reutilizar o ambiente do protótipo SATD: um vault, um provedor, uma perna de 7 dias, sem dinheiro real.) O protótipo precisa responder às duas perguntas que a simulação não responde: existe provedor a 3% (padrão SATD)? E o roll acontece de fato no prazo?
5. **Decidir se o conjunto de oráculos e a rede de provedores são compartilhados com o Satoshi Dollar.** Compartilhar corta o custo de infraestrutura pela metade e dobra a correlação de falha: um conjunto de oráculos comprometido atingiria os dois projetos de uma vez.

## Tese 17 — Alvo mensal −1x em vez de diário (tese radical, integrada 2026-12-11)

**Fonte:** `teses-radicais/T17_alvo-mensal.md` + `simulation/sim_t17_mensal.py` (stdlib only, todos os self-checks passam, exemplo de referência reproduzido exatamente). **Números verificados nesta rodada rodando o script** — todos os valores abaixo batem com `simulation/results_t17_mensal.csv` regenerado; o cenário 29 da simulação principal (`simulate.py`) cruza os mesmos números como referência. Não é decisão tomada: é material preparado para o responsável pelo projeto decidir.

### O que é

Trocar o alvo de −1x o retorno **diário** por −1x o retorno **mensal**: rebalancear só 1x por mês (30 dias), ou quando o preço se mover mais que uma banda larga de 20% da referência do mês. O short é fechado e reaberto 12 vezes por ano em vez de 365, e o custo de execução despenca — mas a sensibilidade diária deriva: no meio do mês o token é exatamente −1x do retorno **desde o início do mês**, o que significa que sua sensibilidade diária é λ = −r / (2 − r), onde r = P/P0 é a razão mês-até-agora. A promessa "−1x" só é verdadeira no fim do mês, por construção.

| BTC mês-até-agora | Alavancagem diária efetiva | Leitura |
|---|---|---|
| −50% (r = 0,50) | −0,33x | um terço do inverso prometido |
| −14,3% (r = 0,857) | −0,75x | borda da banda (a promessa começa a quebrar) |
| 0% (r = 1,00) | −1,00x | exatamente a promessa — por um dia |
| +11,1% (r = 1,111) | −1,25x | borda da banda (a promessa começa a quebrar) |
| +20% (r = 1,20) | −1,50x | 50% mais inverso que o prometido |
| +40% (r = 1,40) | −2,33x | mais que o dobro do inverso prometido |
| +50% (r = 1,50) | NAV zero | short 2x liquidado |

### Os números já medidos (NAV0 = US$ 90.000, DOWN US$ 100, BTC US$ 90.000, meses de 30 dias)

| Cenário | BTC no mês | NAV mensal | NAV diário | Dias fora da banda [−1,25x, −0,75x] |
|---|---|---|---|---|
| M1 lateral ±2% | 0,00% | US$ 90.000 (0,00%) | US$ 88.946,97 (−1,17%) | 0 de 30 |
| M2 lateral ±5% | 0,00% | US$ 90.000 (0,00%) | US$ 83.781,36 (−6,91%) | 0 de 30 |
| M3 lateral ±10% | 0,00% | US$ 90.000 (0,00%) | US$ 68.345,29 (−24,06%) | 0 de 30 |
| M4 queda −2%/dia | −45,45% | **US$ 130.906,41 (+45,45%)** | US$ 163.022,54 (+81,14%) | **23 de 30** |
| M5 alta +2%/dia (2x) | +81,14% | LIQ US$ 0 (dia 21) | US$ 49.093,59 (−45,45%) | 15 de 21 |
| M5b mesma alta, short 1x (USDC) | +81,14% | US$ 16.977,46 (−81,14%), sobrevive | US$ 49.093,59 (−45,45%) | 25 de 30 |
| M6 V (−30%, volta a zero) | 0,00% | US$ 90.000 (0,00%) | US$ 88.485,35 (−1,68%) | 17 de 30 |
| M7 alta +1,25%/dia | +45,16% | **US$ 49.354,80 (−45,16%)** | US$ 61.710,01 (−31,43%) | 22 de 30 |
| M8 alta M5 + banda 20% | +81,14% | **US$ 42.875,08 (−52,36%)**, 3 liquidações | US$ 49.093,59 (−45,45%) | 15 de 30 |

Custo anual de execução (só execução): liquidação diária taker 2x −48,19%/ano; pacote semanal USDC maker 1x −1,55%/ano; **mensal maker 2x −0,72%/ano; mensal maker 1x (USDC) −0,36%/ano**. O M5 mostra o mecanismo da morte: dia 20 NAV US$ 46.264,73 com alavancagem −2,891x; dia 21 o acumulado +51,6% cruza a fronteira de +50% e o NAV vai a zero — uma alta monótona de +2%/dia, sem crash nem gap, mata o vault. A variante com banda (M8) sobrevive à mesma alta com 3 liquidações, alavancagem máxima −1,561x, NAV líquido US$ 42.776,34. A variante 1x USDC (M5b) sobrevive com NAV líquido US$ 16.950,46, mas sua alavancagem deriva até −9,602x no fim do mês.

**O que a T17 NÃO economiza.** O empréstimo é por tempo, não por liquidação: a 2 bps/dia sobre o nocional 2x custa −13,59%/ano sozinho — mensal taker 2x **mais** empréstimo a 2 bps/dia dá **−15,43%/ano**, e a economia some em qualquer venue que cobre empréstimo (na Hyperliquid não há empréstimo, só funding, então lá a economia é real). O funding também é por tempo, mas a favor do short na taxa de 2026: o cenário M9 (lateral ±2%, funding +1,53 bps/dia) recebe **US$ 826,20** no mês contra uma única liquidação maker de US$ 54,00 — o funding paga a liquidação mensal ~15x, e o mês líquido fecha em **US$ 90.772,20 (+0,86%)**. O swap USDC→wBTC (TODO 11) é por volume de PnL realizado e não cai com a frequência.

### Trade-off

**O que resolve:** o custo de execução quase some (−0,72%/ano maker 2x, −0,36%/ano com o pacote USDC — mais barato que o próprio pacote semanal) e o decaimento intra-mês some junto: um mês lateral que termina plano custa 0,00% bruto em qualquer volatilidade, contra −1,17% a −24,06% do token diário. E o funding de 2026 paga a liquidação mensal com folga de ~15x.

**O que quebra:** muda o que o produto **é**. Num crash constante o token mensal paga menos (M4: +45,45% onde o diário paga +81,14% — 35,7 pontos a menos, porque a alavancagem some para −0,375x no fim do mês). Num rally constante ele perde mais — e pode morrer: M7 (−45,16% vs −31,43% do diário, sem liquidação) e M5 (liquidado no dia 21 de um mês de +2%/dia). A fronteira de liquidação vira +50% **por mês**: BTC já teve meses acima de +50% nas altas de 2013 e 2017, então a liquidação mensal é um evento realista, não um caso de cauda — enquanto a maior alta diária de BTC desde 2014 foi +25,2%, e o produto diário quase nunca chegaria perto do seu limite. Em meses de tendência o token passa a maior parte dos dias fora da própria promessa (23 de 30 em M4, 22 de 30 em M7). E o mint/resgate mensal em lote é forçado, não escolhido: um entrante no meio do mês tem referência diferente dos holders, e o vault de short único não acompanha duas referências — ou o mint/resgate só acontece no rebalanceamento mensal (espera de até T+30), ou o vault precisa de contabilidade por coorte (tranches por mês de entrada). O keeper (gatilho de 5%) e o circuit breaker (15%) precisariam ser redefinidos, porque sob a T17 um movimento de 5% mês-até-agora é rotina.

**Limite honesto que decide se é construtível:** M9 aplica aqui também — são caminhos de 30 dias construídos à mão, não história real de BTC 2020–2026. Antes de qualquer decisão, a T17 precisa do mesmo backtest que o desenho principal ainda deve: com que frequência um mês-calendário de +50% de fato ocorreu, e com que frequência a banda de 20% teria disparado. A variante 1x herda o risco de depeg do USDC (cenário 25) e o custo do swap de resgate (cenário 26), nenhum dos dois dentro dos −0,36%/ano.

### Recomendação: não é substituição direta do DOWN diário — só como série mensal separada ("DOWN-M"), ou com banda, e só depois do backtest real

A T17 resolve o custo quase por completo, mas ao preço de mudar a promessa: −1x só no fim do mês, instrumento de crash pior, instrumento de rally frágil (morre num mês de +2%/dia a 2x), e sensibilidade diária que deriva para −0,375x ou −2,9x dentro de um mês de tendência comum. A variante com banda de 20% conserta a morte e limita a deriva a −1,56x, ao preço de travar as perdas mais cedo. **Viável só como série mensal separada ("DOWN-M") com a alavancagem efetiva divulgada ao vivo, ou como T17 + banda de 20% — e só depois do backtest de história real (M9) precificar com que frequência a fronteira mensal mataria o vault.** Não decidir isolada: decidir contra o pacote §10, porque o pacote já corta o custo para −1,55%/ano mantendo o −1x diário exato — a T17 só se justifica se o responsável pelo projeto pesar a economia extra (~1,2 ponto/ano) acima da mudança de produto.

### O que o responsável pelo projeto precisa decidir (Tese 17)

1. **Aceita que o produto vire mensal** — uma aposta em onde o BTC termina o mês, não um hedge diário — ou rejeita a T17 e mantém o alvo diário?
2. **Aceita o lote mensal de mint/resgate** (espera de até T+30 para entrar/sair), que a T17 força? Sem ele a economia não existe.
3. **Banda ou sem banda?** Mensal puro (mais barato, morre num mês de +2%/dia) ou banda de ±20% (sobrevive, trava as perdas mais cedo, ~3 liquidações num mês de tendência)?
4. **Short 2x (wBTC, fronteira +50%/mês) ou 1x (pacote USDC, fronteira +100%/mês)?** A variante 1x sobrevive ao rally, mas sua alavancagem deriva até −9,6x no fim do mês.
5. **Ordenar o backtest de história real (M9) para a T17** — frequência de meses-calendário de +50% e de disparos da banda — antes de decidir qualquer item acima?

---

## Tese 18 — Rebalanceamento por sinal (momentum de 7 dias) (tese radical, integrada 2026-12-11)

**Fonte:** `teses-radicais/T18_rebalanceamento-por-sinal.md` + `simulation/sim_t18_sinal.py` (stdlib only, todos os self-checks passam, exemplo de referência reproduzido exatamente). **Números verificados nesta rodada rodando o script** — todos os valores abaixo batem com a saída e com `simulation/results_t18_sinal.csv` regenerado; o cenário 30 da simulação principal (`simulate.py`) cruza os mesmos números como referência. Não é decisão tomada: é material preparado para o responsável pelo projeto decidir.

### O que é

Trocar o gatilho de rebalanceamento — hoje relógio (diário) ou nível (Tese 3: desvio de 5% da referência) — por um sinal de direção transparente: rebalancear só quando o momentum de 7 dias do BTC, m7 = P_d/P_{d−7} − 1, passar de 5% em qualquer direção (variante estrita T18-S: 10%), com backstop de 14 dias sem rebalancear. A diferença para a Tese 3 é o ponto da tese: desvio é regra de nível e dispara em oscilação pura que vai reverter; momentum é regra de direção e, numa oscilação com reversão à média, fica perto de zero e **não** dispara — o vault anda na fórmula linear e, se o preço voltar à âncora, não paga decaimento nenhum. Em tendência, o momentum cresce e o sinal dispara, travando o composto diário. Limiares escolhidos a priori (5%/10%, backstop 14d), sem busca em grade — ajuste fino em caminho toy seria overfitting. Custo modelado: liquidação maker USDC 0,03% (pacote §10), funding zero para isolar o sinal.

### Os números já medidos (NAV0 = US$ 90.000, DOWN US$ 100, BTC US$ 90.000)

| Caminho | Diário | Semanal (pacote) | **T18 (5%)** | T18-S (10%) | Nunca |
|---|---|---|---|---|---|
| B lateral ±2%, 30d | US$ 88.149,45 (−2,06%) | US$ 89.751,03 (−0,28%) | **US$ 89.947,09 (−0,06%), 2 disparos** | US$ 89.947,09, 2 | US$ 90.000 |
| C lateral ±5%, 30d | US$ 83.027,91 (−7,75%) | US$ 89.037,59 (−1,07%) | US$ 89.234,07 (−0,85%), 12 disparos | **US$ 89.948,71 (−0,06%), 2** | US$ 90.000 |
| D crash −10%/dia, 10d | US$ 232.800,96 (+158,67%) | US$ 174.017,22 (+93,35%) | **US$ 182.082,98 (+102,31%), 4** | US$ 182.082,98, 4 | US$ 148.618,94 |
| E spike +8% e volta, 14d | US$ 88.560,06 (−1,60%) | US$ 88.877,66 (−1,25%) | US$ 88.877,66 (−1,25%), 2 | **US$ 89.973,00 (−0,03%), 1** | US$ 90.000 |
| G salto +45% em 1 dia | US$ 49.295,19 | US$ 49.473,00 | US$ 49.384,02, 7 disparos | US$ 49.384,02, 7 | US$ 49.500 |
| H ano semeado σ=2%/dia (BTC −54,93%) | US$ 154.004,00 (+71,12%) | US$ 167.572,55 (+86,19%) | US$ 168.770,43 (+87,52%), **136 disparos** | US$ 163.906,58 (+82,12%), 39 | US$ 139.437,34 |
| I ano semeado com regimes (BTC −14,81%) | US$ 75.927,51 (−15,64%) | US$ 56.287,81 (−37,46%) | US$ 82.406,14 (−8,44%), **146 disparos** | **US$ 84.825,70 (−5,75%), 83** | US$ 103.329,39 |

Custo anual de execução (só execução, maker USDC): pacote semanal **−1,55%/ano**; **T18 (5%): −4,00%/ano (H) e −4,29%/ano (I)** — dispara 136–146 vezes/ano, ~2,6x o pacote que devia vencer, porque o retorno de 7 dias de um passeio com σ=2%/dia tem desvio de ~5,3%, então |m7| ≥ 5% acontece ~1/3 do tempo e continua disparando enquanto o movimento está na janela (clustering). **T18-S (10%): −1,16%/ano em H (vence o semanal) e −2,46%/ano em I (não vence)** — os dois anos semeados já discordam entre si. No lateral quieto (B) o arrasto extrapolado é −0,73%/ano contra −1,45%/ano do semanal: é lá, e só lá, que a tese funciona como desenhada. A variante com volatilidade (T18-V, v7 ≥ 4%/dia) é pior em tudo que difere (C: 24 disparos, US$ 84.377,72, −6,25%) — descartada na própria tese.

**Três modos de falha estruturais, quantificados.** (1) **Whipsaw:** em C (±5% alternado), **11 dos 12 disparos da T18 foram whipsaw** — o momentum de 7 dias numa oscilação de período 2 *é* a oscilação; sinal de momentum não distingue oscilação periódica de tendência só com preço. Um disparo falso isolado (E) custa US$ 1.122,34 (1,25% do NAV). (2) **Atraso:** a janela é cega nos primeiros 6 dias de qualquer tendência — no crash D o primeiro disparo é no dia 7, com NAV **−21,79% atrás do diário** naquele dia. (3) **Emboscada:** salto de +45% em um dia deixa o NAV em **US$ 49.500 com ou sem sinal** — sinal que olha para trás não previne o movimento, só reage, e ainda paga 7 disparos seguidos de momentum velho (US$ 115,98 contra US$ 27,00 do semanal). **A T18 não muda a fronteira de liquidação C1 em nada:** a fronteira é por período (+50% no short 2x, +100% no 1x); o sinal só muda quanto dura o período. Só a Tese 7 ou o short 1x do pacote movem a fronteira.

### Trade-off

**O que resolve:** no regime para o qual foi desenhada — mercado quieto, com reversão à média — ela rebalanceia 2 vezes por mês em vez de 30 e termina o lateral de ±2% em −0,06% contra −2,06% do diário; e em tendência acompanha melhor que o calendário semanal (crash +102,31% vs +93,35%; ano de regimes −8,44% vs −37,46%, porque o semanal apanha mais na perna de alta). O valor dela, onde existe, é tracking, não custo.

**O que quebra:** o limiar principal de 5% é sensível demais para um mercado que anda ~2%/dia — 136–146 disparos/ano e arrasto de −4,00% a −4,29%/ano contra −1,55%/ano do pacote semanal. A variante estrita conserta o custo num ano semeado e não no outro. E whipsaw, atraso e emboscada não são problemas de ajuste: são limites do sinal. A leitura estrutural da tese vale registrar: quanto menos rebalanceia, mais o NAV final depende só do preço final (fórmula linear, sem caminho) — "nunca rebalancear" vence a coluna de NAV nos dois anos semeados pagando zero, mas apostando a vida do vault em nunca haver +50% dentro de um período longo. Rebalancear é o que compra sobrevivência contra o penhasco; decaimento e custo são o preço. O trabalho do sinal era comprar essa sobrevivência mais barato que o calendário — com 5%, não compra; com 10%, às vezes.

**Limite honesto que decide se é construtível:** M9 aplica aqui também — caminhos toy (alternâncias à mão e dois anos gaussianos semeados, sem caudas gordas, sem março de 2020 nem 2021). Funding zero (M8: funding real correlaciona com o caminho), execução instantânea a maker (o fallback M4 não está no modelo, e o rebalanceamento por sinal num gap é justamente a ordem com mais chance de não preencher), só fechamentos diários (spike intradiário invisível). No contrato, o keeper precisaria de 7 dias de histórico de preço on-chain (leituras de oráculo ou TWAP — território da Tese 8) e a avaliação diária do sinal não pode virar nova superfície de exploração do keeper (cf. lacuna da Tese 4). A T18 compõe com o pacote USDC e com a Tese 1 (liquidação preguiçosa paga menos por disparo) e compete com a Tese 3 (nível vs direção — precisaria de uma política combinada, não dois gatilhos independentes); nenhuma combinação foi simulada.

### Recomendação: não adotar como escrita — manter como gatilho candidato e deixar o backtest real (M9) decidir a variante estrita

A ideia do sinal é sólida no regime quieto e acompanha tendência melhor que o semanal, mas o limiar de 5% perde do pacote em custo em todo ano medido, e os três modos de falha são estruturais. **Não adotar a T18 como escrita. O próximo passo não é mais ajuste em caminho toy: é o backtest em fechamentos diários reais de BTC 2020–2026 (M9) — o mesmo que a revisão adversarial exige do projeto inteiro — com custos, funding e a fronteira de +50%. Se o sinal (5% e 10%, backstop 14d) não vencer o lote semanal em história real, descartar.** Se vencer, limiar, backstop e um cooldown entre disparos (para matar o clustering) saem do backtest, não desta tese. Decidir contra o pacote §10 e junto com a Tese 3 (política de gatilho única), não isolada.

### O que o responsável pelo projeto precisa decidir (Tese 18)

1. **Ordenar o backtest de história real (M9) incluindo a T18** (5% e 10%, backstop 14d, com custos/funding/fronteira) antes de qualquer adoção — ou arquivar a T18 já, dado que ela perde do pacote em custo nos anos toy?
2. **Se o backtest apoiar: limiar estrito de 10%** (a evidência toy aponta para ele) **e cooldown de 2–3 dias entre disparos** para matar o clustering?
3. **Política de gatilho única:** sinal de momentum (T18) substitui o desvio de nível da Tese 3, combina com ele, ou a Tese 3 fica e a T18 sai?
4. **Aceita o custo on-chain** de 7 dias de histórico de preço para o keeper avaliar o sinal (estado e gás a cada checagem, superfície nova de exploração)?

---

## Tese 19 — Vault pareado UP/DOWN, sem short externo (tese radical, 2026-12-11)

**Fonte:** `teses-radicais/T19_vault-pareado-up-down.md` + `simulation/sim_t19_pareado.py` (stdlib only, self-checks passam, exemplo de referência reproduzido: −50% na época → NAV US$ 135.000, resgate 3 BTC na variante BTC). Cenário 32 da simulação principal cruza os mesmos números. Não é decisão tomada.

### O que é

Questiona a premissa comum a perp, empréstimo (Tese 6), puts (T15) e DLC (T16): a de que o outro lado do DOWN é um mercado externo pago em funding/prêmio/spread. Na T19 um segundo token, **UP**, deposita do lado long do mesmo vault e o ganho de um é a perda do outro, por construção — sem venue, funding, margem, liquidação por keeper, ponte (M7), custódia de margem nem execução assíncrona (Tese 4). Épocas de 7 dias. Duas variantes com o mesmo payoff bruto do DOWN: **A, estável 1:1** (DOWN e UP depositam US$ 90.000 em USDC; NAV_DOWN = NAV0·(2 − P/P0), NAV_UP = 2·NAV0 − NAV_DOWN — quebra o invariante de lastro em BTC e o resgate em BTC exige swap, cenário 26) e **B, BTC 1:2** (DOWN 1 BTC, UP 2 BTC, pool de 3 BTC; NAV_DOWN = 2·P0 − P, NAV_UP = 4·P − 2·P0, um +2x que zera a −50% na época; resgate nativo em BTC dos dois lados). O 1:2 é mínimo provado: com 1:1 em BTC, a −50% o DOWN pede US$ 135.000 de um pool de 2 BTC que vale US$ 90.000 — não cabe.

### Os números já medidos (NAV0 = US$ 90.000, época de 7 dias)

Pareado (bruto, custo/funding zero, re-pareamento total assumido) vs pacote semanal USDC (maker 0,03%/liquidação) vs pacote + funding correlacionado M8 (1,53 + 300·r bps/dia no nocional 1x, inclinação ilustrativa):

| Caminho | Pareado | Perp | Perp+funding |
|---|---|---|---|
| Plano 28d | US$ 90.000,00 | US$ 89.892,05 | US$ 90.277,94 |
| Lateral ±5%, 28d | US$ 89.144,90 | US$ 89.037,97 | US$ 89.610,71 |
| Crash −10%/dia ×14 | **US$ 208.402,23** | US$ 208.277,21 | US$ 201.541,00 |
| Rally +5%/dia ×14 | US$ 31.637,69 | US$ 31.618,71 | **US$ 32.665,63** |
| Emboscada +50% / queda −50% | US$ 45.000 / US$ 135.000 | US$ 44.973 / US$ 134.919,01 | US$ 46.428,20 / US$ 133.849,53 |
| +100% na época / −90% na época | US$ 0 / US$ 171.000 | US$ 0 / US$ 170.897,42 | US$ 0 / US$ 168.818,05 |

Três leituras: (1) contra o perp sem funding a economia é só o maker, −1,55%/ano — o valor do pareado é remover superfícies, não arrasto; (2) contra o perp com funding, o pareado é um short com funding travado em zero: perde o funding positivo do plano/rally (+US$ 386,18 em 28 dias planos) e não paga o negativo do crash (vantagem de US$ 6.861,23 sobre o perp+funding) — hedge de regime de funding (M2/M8) pago com o carry dos regimes bons; (3) a fronteira terminal não muda (+100% na época zera nas três trilhas; teto de ganho +100%/época, sem promessa de 1/P), mas o +50% custa −50% sem liquidação, contra terminal no 2x atual.

**O problema que decide: re-pareamento pró-cíclico.** Depois de uma época de −50%, os pools são DOWN US$ 135.000 / UP US$ 45.000 e só **33,3%** do DOWN se re-pareia sem US$ 90.000 de dinheiro UP novo (−30% → 53,8%, faltam US$ 54.000; épocas de alta re-pareiam 100%). A capacidade encolhe no crash, quando o DOWN mais vale e comprar UP parece pior. Saídas não simuladas: híbrido (excesso migra para a perp — com demanda DOWN:UP de 2:1, 50% pareia e o arrasto misturado cai para ≈ −0,78%/ano; 3:1 → ≈ −1,03%/ano), fila/redução forçada, ou prêmio de pareamento pago pelo DOWN ao UP (funding interno — a comparação vira o preço dele vs o funding da perp).

### Trade-off

**Resolve:** venue, ponte e custódia (M7), execução assíncrona (Tese 4), fallback maker→taker (M4), margem/liquidação por keeper e regime de funding deixam de existir na parte pareada; na variante B, é a única tese até aqui que preserva lastro e resgate em BTC sem mercado externo nenhum. **Quebra:** a capacidade passa a ser a demanda pelo UP — não medida em tamanho nem preço (long alavancado existe em venue centralizada, mas isso não prova demanda neste formato); re-pareamento pró-cíclico; oráculo de fechamento da época vira o vetor principal (Tese 8 continua); saída no meio da época sem desenho; substância jurídica de contrato de diferença bilateral não analisada; M9 aplica (caminhos à mão, sem história real).

### Recomendação: não é substituto da perp — camada híbrida candidata e pergunta de produto

Não adotar como substituto: economia pequena, capacidade pró-cíclica. Vale (a) como camada híbrida — parear o que a demanda UP absorver, perp no resto, economizando proporcionalmente — e (b) como pergunta de produto: o UP (long +1x sem venue, ou +2x em BTC) atrai o outro lado do mercado que o DOWN sozinho não atrai. **Decidir junto com o pacote §10; se o pacote for recusado, o peso da T19-B sobe**, por ser a única rota sem venue que mantém o invariante BTC.

### O que o responsável pelo projeto precisa decidir (Tese 19)

1. **O UP interessa como produto**, ou o projeto é só o DOWN e o outro lado é infraestrutura?
2. **Variante A** (estável 1:1, quebra lastro em BTC) **ou B** (BTC 1:2, UP +2x que zera a −50% na época)?
3. **Híbrido** (pareado + perp no excesso) ou pareado puro com fila de resgate quando falta UP?
4. **Prêmio de pareamento** pago pelo DOWN ao UP se for o preço da demanda — até quanto, contra o funding da perp?
5. **Trilha pareada no backtest M9** (re-pareamento limitado pela demanda assumida) junto com as existentes?

---

## Tese 20 — Futuros datados trimestrais: carry travado na base, sem funding (tese radical, 2026-12-11)

**Fonte:** `teses-radicais/T20_futuros-datados.md` + `simulation/sim_t20_futuros.py` (stdlib only, self-checks passam, exemplo de referência reproduzido com base zero: −50% na semana → NAV US$ 135.000 menos a taxa de delta, resgate 3 BTC). Cenário 33 da simulação principal cruza os mesmos números. Quantifica a Tese 13 do relatório, que existia sem número. Não é decisão tomada.

### O que é

Questiona a premissa de que o carry do short é funding flutuante (+5,6%/ano em 2026, 20,1% das horas negativas, correlacionado com o caminho — M2/M8). Num futuro datado o carry é a **base** travada na abertura: contango paga ao short na convergência, backwardation cobra dele. Arbitragem amarra base ≈ funding esperado + juros — não há carry grátis, há troca de carry flutuante por carry fixo trimestral. Três trilhas (USDC, short 1x, semanal, 52 semanas, base neutra +5,6%/ano): **perp** (pacote: liquidação cheia 0,03%/semana + funding), **fut-adj** (futuro trimestral, ajuste semanal de delta com maker 0,015% só sobre o delta, rolagem 0,03%/trimestre) e **fut-hold** (sem ajuste no trimestre, deriva tipo T17).

### Os números já medidos (NAV0 = US$ 90.000, base +5,6%/ano)

| Caminho 52 semanas | Perp | Fut-adj | Fut-hold |
|---|---|---|---|
| Plano | US$ 93.708,98 | **US$ 95.094,49** | US$ 95.061,22 |
| Lateral +5%/−4,76% semanal | US$ 82.788,53 | US$ 83.847,63 | **US$ 94.176,61** |
| Crash −10%/semana ×13 | US$ 323.097,62 | **US$ 330.267,45** | US$ 164.980,29 |
| Rally +5%/semana ×13 | US$ 48.140,19 | **US$ 48.626,84** | US$ 12.032,73 |
| +100% semana 1 | US$ 0 | US$ 0 | US$ 0 |

**Base de equilíbrio no plano: +4,13%/ano** (fut-adj = perp), contra funding de +5,6%/ano. Sensibilidade: base −10%/ano no plano deixa o fut-adj em US$ 81.353,04 — backwardation custa ~US$ 8.647 no ano; base 0% deixa US$ 89.919,02 (só as rolagens).

### Trade-off — e a ressalva que come a vantagem

**A vantagem de ~1,47 ponto/ano não é do futuro, é do ajuste de delta.** O modelo do pacote cobra liquidação cheia toda semana; nada impede a perp de ajustar só o delta (espírito da Tese 1). Se ela ajustar, a vantagem some e sobra só carry travado vs flutuante. O preço do futuro é venue: datado líquido é centralizado (custódia, KYC, margem de variação) ou ilíquido on-chain — superfícies piores que a ponte do M7. Fut-hold é a T17 trimestral: vence no lateral, perde em tendência, não é o mesmo produto. Base real não medida (nenhum número é cotação); contrato inverso (margem em BTC) fora do modelo; M9 aplica.

### Recomendação: não é caminho principal — o valor é a pergunta sobre o pacote

Não adotar futuro datado como caminho principal. A T20 vale por (a) forçar a pergunta "por que o pacote liquida cheio em vez de ajustar delta?" — ~1,47 ponto/ano em jogo no número de capa −1,55%/ano — e (b) deixar a régua de +4,13%/ano de base para se um dia houver futuro datado on-chain líquido. **Decidir junto com o pacote §10 e com a Tese 1.**

### O que o responsável pelo projeto precisa decidir (Tese 20)

1. **O pacote deve ajustar delta** em vez de liquidar cheio toda semana? Re-derivar o −1,55%/ano antes de decidir o pacote?
2. **Carry travado trimestral** vale venue centralizada com custódia? (Recomendação registrada: não como caminho principal.)
3. **Medir base trimestral realizada** junto da série do M9, contra a régua de +4,13%/ano?
4. **Fut-hold trimestral** como série separada (tipo T17) ou arquivar com a decisão da T17?

---

## Tese 21 — Alavancagem por volatilidade (vol-target): o alvo não precisa ser −1x fixo (tese radical, 2026-12-11)

**Fonte:** `teses-radicais/T21_alavancagem-por-volatilidade.md` + `simulation/sim_t21_vol.py` (stdlib only, self-checks passam). Cenário 34 da simulação principal cruza os mesmos números. **Muda a invariante −1x — não é decisão tomada**, é material contra o pacote §10 e junto com a Tese 7.

### O que é

Questiona o alvo fixo: o decaimento cresce com o quadrado do movimento e com L, e a fronteira terminal semanal é +1/L. Três trilhas (USDC, semanal, 52 semanas): **fixo-1** (pacote), **fixo-0,5** (produto −0,5x honesto, a régua) e **adapt** — `L = clip(3,5%/RMS(4 semanas), 0,25, 1,0)`, L=1 nas 4 primeiras semanas. A regra é simétrica: não distingue volatilidade boa (crash) de ruim (lateral violento).

### Os números já medidos (NAV0 = US$ 90.000, alvo 3,5%/semana)

| Caminho 52 semanas | Fixo-1 | Fixo-0,5 | Adapt |
|---|---|---|---|
| Plano | US$ 93.708,98 | US$ 91.836,13 | US$ 93.708,98 |
| Lateral +5%/−4,76% | US$ 82.788,53 | US$ 87.669,06 | US$ 85.606,09 |
| Volátil +10%/−9,09% | US$ 58.200,46 | **US$ 76.880,63** | **US$ 79.088,18** |
| Crash −10%/sem ×13 | **US$ 323.097,62** | US$ 173.113,02 | US$ 185.750,88 |
| Emboscada +50% sem. 1 | US$ 46.904,91 | US$ 68.889,45 | US$ 46.877,60 |
| +100% sem. 1 | US$ 0 | **US$ 45.942,78** | US$ 0 |
| Rally +2%/sem ×52 | US$ 32.812,03 | US$ 54.471,14 | US$ 32.812,03 |
| Volátil 26 sem, depois crash | **US$ 254.628,13** | US$ 158.391,34 | US$ 132.447,68 |

Sensibilidade: alvo 2,5% melhora o lateral volátil (US$ 81.772,31) e piora o crash (US$ 170.025,96); alvo 5,0% inverte. Nenhum alvo vence nos dois — é a simetria, não calibração.

### Trade-off

O adapt só vence no lateral violento sustentado — e mesmo lá perde 12% no ano. O preço é o crash: abre mão de 42% do ganho (US$ 185.750,88 vs US$ 323.097,62), e se o crash vem após volatilidade, chega desarmado e fica abaixo até do fixo-0,5. Três cegueiras: emboscada sem histórico morde em L=1 (morre no +100% igual ao fixo-1); tendência calma +2%/semana mantém L=1 o ano todo; pós-choque, o L no piso coleta menos funding que o fixo-1. A régua honesta é o fixo-0,5: entrega quase toda a proteção com promessa simples.

### Recomendação: não adotar vol-target — se houver série menor, que seja −0,5x fixo

A T21 vale como prova numérica de por que a redução de L precisa ser **assimétrica** (Tese 7: só após altas) e de que uma eventual série de menor alavancagem deve ser fixa e nomeada (−0,5x), não uma regra variável que o comprador não consegue precificar. **Decidir junto com o pacote §10 e a Tese 7.**

### O que o responsável pelo projeto precisa decidir (Tese 21)

1. **Série −0,5x fixa** como produto separado interessa, ou o DOWN é −1x ou nada?
2. **A T21 fecha a porta** da redução simétrica de L, deixando só a assimétrica da Tese 7?
3. **Trilhas fixo-0,5/adapt no backtest M9** para medir frequência de regimes antes de arquivar?

---

## Tese 22 — Rendimento do colateral: o lastro é a margem (tese radical, 2026-12-11)

### O que é

Segregar uma fração `f` do colateral USDC para render `y`/ano fora da venue. Como o colateral é a margem do short, a margem cai para `(1−f)·NAV`, a fronteira de liquidação semanal cai de +100% para `+(1−f)` e sobra um piso de `f·NAV` após a liquidação (short reaberto na semana seguinte). Variante MARGEM-y: rendimento sobre 100% da margem dentro da venue, se ela pagasse (hipótese não verificada; risco de dupla contagem com o componente de juros do funding). Grade ilustrativa `y=4%/ano` — nenhum protocolo foi cotado.

### Os números já medidos (NAV0 = US$ 90.000, semanal, 52 semanas, y=4%/ano ilustrativo)

- Plano: base US$ 93.708,98; SEG-0,25 US$ 94.649,94; SEG-0,5 US$ 95.600,17; SEG-0,75 US$ 96.559,76; MARGEM-y US$ 97.528,79 — rendimento é só `f·y`/ano.
- Lateral +5%/−4,76%: base US$ 82.788,53; SEG-0,5 US$ 84.465,37. Rendimento de equilíbrio para zerar o ano: **16,67%/ano** sobre a metade segregada; lateral volátil +10%/−9,09% (base US$ 58.200,46; SEG-0,5 US$ 59.391,48): **86,42%/ano**. Yield não conserta o decaimento.
- Emboscada +60% semana 1: base US$ 37.544,09; SEG-0,5 US$ 47.767,02 (piso). +100%: base e MARGEM-y zeram; SEG-0,25 US$ 23.650,66; SEG-0,5 US$ 47.767,02; SEG-0,75 US$ 72.355,82. Rally +30%/semana ×4: SEG-0,75 US$ 30.444,26 vs base US$ 22.541,06 — liquida na semana 1 e para de perder: knock-out, não −1x.
- Whipsaw intradia (+60% intradia, fecha plano): base US$ 90.000; SEG-0,5 US$ 45.000 (keeper espera) a US$ 61.875,00 (reabre no pico). Evento de perda no empréstimo (f=0,5, y=4%): haircut de 20% sobre a metade segregada = −10% do NAV = 5,3 anos de rendimento; 100% = −50% do NAV = 34,7 anos.

### Trade-off

O rendimento é pequeno e honesto (`f·y`); o efeito grande é o piso pós-liquidação, comprado com fronteira menor, whipsaw intradia dependente do keeper (Tese 4), fila de resgate na fração ilíquida (não modelada) e risco de terceiro sobre o lastro. Compete com a Tese 7, que busca proteção parecida sem entregar o lastro a protocolo de empréstimo.

### Recomendação: yield fora do argumento de viabilidade — segregação só como knock-out nomeado

O equilíbrio de 16,67–86,42%/ano fecha a porta do "yield compensa o decaimento" com números. Se um dia houver segregação, que seja produto nomeado (knock-out com piso), `f` pequeno (0,25: fronteira +75%, piso 25%) e só após cotar rendimento e risco reais. **Decidir junto com o pacote §10 e a Tese 7.**

### O que o responsável pelo projeto precisa decidir (Tese 22)

1. **Yield fora do argumento de viabilidade**, ou quer cotação real de rendimento/risco antes de arquivar?
2. **Knock-out com piso** interessa como produto nomeado, ou a proteção fica só com a Tese 7 assimétrica?
3. Se segregar um dia: **teto de `f`** (0,25?) e regra de fila de resgate da fração ilíquida?

---

## Tese 23 — Tranches escalonadas: o lote semanal não precisa ser um bloco só (tese radical, 2026-12-11)

**Fonte:** `teses-radicais/T23_tranches-escalonadas.md` + `simulation/sim_t23_escalonado.py` (stdlib only, self-checks passam, exemplo de referência reproduzido em modo bruto: −50% na semana → NAV US$ 135.000, +50% → US$ 45.000, +100% num dia → zero; ESC degenerado com as 7 tranches no mesmo dia reproduz o semanal ao centavo). Cenário 36 da simulação principal cruza os mesmos números. **É variante do pacote §10, não rival — não é decisão tomada.**

### O que é

Dividir o vault do pacote §10 (USDC, short 1x) em 7 tranches iguais, cada uma rebalanceando num dia diferente da semana. Cada tranche liquida 1x/semana (custo maker proporcional total igual: 0,03% do NAV/semana), mas o NAV agregado existe todo dia — mint/resgate diário em vez da espera T+7 da Tese 12. Mecanismo: composto parcial diário (1/7 reancora por dia) a custo semanal. Pesos das tranches derivam livremente; tranche liquidada fica morta na simulação.

### Os números já medidos (NAV0 = US$ 90.000, passos diários, 364 dias)

- Plano: semanal US$ 93.693,04; ESC-7 US$ 93.693,06; diário US$ 85.322,28. Lateral +2%/−1,96% diário: semanal e ESC-7 empatam (US$ 91.804,07/06); diário US$ 73.970,57.
- Tendência: crash −3%/dia ×14 ESC-7 US$ 134.576,50 vs semanal US$ 133.082,89 (+US$ 1.493,61) e diário US$ 129.049,53; rally +3%/dia ×14 ESC-7 US$ 56.720,34 vs semanal US$ 55.604,40. Rally rápido +10%/dia ×7: semanal US$ 4.900,21 (quase na fronteira +100%/semana), ESC-7 US$ 24.080,81 sem liquidar tranche, diário US$ 40.814,25.
- Gap não perdoa: emboscada +60% empata com o semanal ao centavo (US$ 37.537,53); +100% num dia zera as 7 tranches juntas. Queda −50% num dia empata (US$ 140.489,31/33).
- Transiente de bootstrap único: ciclo semanal líquido zero ESC-7 US$ 93.388,14 vs semanal US$ 93.693,04 (−US$ 304,90 da primeira semana com períodos de 1–7 dias); no ano 2 do mesmo caminho a razão de crescimento é idêntica (1,041 em 728 dias).
- Fase não diversifica: ciclo de 10 dias líquido zero em 10 rotações, amplitude do resultado US$ 7.117,16 (semanal) vs US$ 7.594,33 (ESC-7) — maior, porque os pesos derivam e compõem.
- `L_eff` de entrada: desvio máximo de 19,94% (crash) e 30,49% (rally), médias 0,84%/1,19%; após +60%, ~4x o NAV voltando a 1 ao longo da semana. O semanal desvia igual ou mais dentro da semana (máx. 32,28%/59,48%), mas tem um dia conhecido com `L_eff = 1` exato; o ESC-7 nunca tem.

### Trade-off

Primeira tese que melhora o pacote §10 por dentro: mesmo custo proporcional, mint diário, composto parcial que vence o bloco em tendência e sobrevivência a rally gradual — sem mudar lastro, venue nem o −1x semanal por tranche. Cobra complexidade de contrato (7 âncoras, alocação do dinheiro novo, tranche morta), custo fixo de keeper/gás ×7 por semana (a igualdade de custo é só da taxa proporcional; em vault pequeno o custo fixo decide) e promessa de entrada de exposição média, não −1x puro. Não protege contra gap nem diversifica fase.

### Recomendação: candidato a variante do pacote §10 — decidir junto com ele

Se o pacote for aceito, a pergunta vira "bloco semanal ou ESC-7?", dependendo do valor do mint diário, do custo fixo real por liquidação e da aceitação do `L_eff` de entrada. Se o pacote for recusado, a T23 arquiva junto (pressupõe USDC + short 1x). **Decidir junto com o pacote §10.**

### O que o responsável pelo projeto precisa decidir (Tese 23)

1. **Mint/resgate diário** vale a complexidade das 7 tranches, ou a espera T+7 é aceitável?
2. Aceita vender **exposição média** (`L_eff` ≠ 1 na entrada), desde que escrito no produto?
3. **Tranche morta**: fica morta, é recapitalizada pelas vivas ou reaberta pelo fundo de seguro?
4. Medir o **custo fixo por liquidação** (keeper/gás) junto da escolha de venue?

---

## Tese 24 — O numerário: "−1x" medido em dólar ou em BTC? (tese radical, 2026-12-11)

**Fonte:** `teses-radicais/T24_numerario-btc.md` + `simulation/sim_t24_numerario.py` (stdlib only, self-checks passam; alvo −50%/+50% na semana → NAV US$ 67.500 nos dois, resgate 1,5/0,5 BTC; +100% → zero; plano do pacote US$ 93.708,98). Cenário 37 da simulação principal cruza os mesmos números. **Muda a invariante do alvo — não é decisão tomada.**

### O que é

O alvo −1x é em dólar, mas depósito/resgate são em BTC: perto da âncora o pacote é ≈−2x em BTC (semana de −10% resgata +22,22% em BTC; +10% resgata −18,18%). A T24 ancora o resgate em exatamente −1x em BTC (`resgate0·(2−P/P0)` semanal). O NAV em dólar vira fator 1−r² — nunca ganha em dólar numa semana. É acumulador linear de BTC, não inverso em dólar, e o payoff côncavo (delta zero na âncora) não é replicável com posição estática.

### Os números já medidos (NAV0 = US$ 90.000, resgate 1 BTC, 52 semanas)

- Crash −10%/sem ×13: pacote US$ 323.097,62 / 14,1234 BTC; alvo US$ 78.976,89 / 3,4523 BTC; hedge delta diário US$ 80.351,43 / 3,5124 BTC. Queda −2%/sem ×52: pacote 8,3275 BTC vs alvo 2,8003 BTC.
- Rally +2%/sem ×52 e queda −2%/sem ×52 deixam o alvo com o mesmo NAV em dólar (US$ 88.146,97; resgate 0,3497 vs 2,8003 BTC) — a simetria 1−r² denuncia o produto. Alvo vence o pacote em BTC só no rally (0,5133 vs 0,2837) e na emboscada +60% (0,4000 vs 0,2607).
- O hedge delta diário **super-replica** o alvo (erro discreto −0,5·V″·dP² > 0): oscilação intra-semana com semana plana deixa 2,1637 BTC (caminho construído, mede a fórmula, não retorno esperado); salto de +100% deixa US$ 90.277,40 em vez de zero; queda de −50% deixa 1,9989 vs 1,5000 BTC do alvo. Mas dois saltos de +60% na mesma semana zeram o hedge (re-hedgeado short em −1,2 BTC no topo) e o delta short cresce sem teto — margem não modelada.

### Trade-off

Não é troca de alvo, é exposição de que a invariante está subespecificada sem numerário nomeado — e a escolha atual (dólar) já tem consequência grande em BTC. Série em BTC seria outro produto, competindo com a T15 (puts) pelo payoff côncavo. Valor imediato: rotulagem honesta (−1x em dólar ≈ −2x em BTC, exemplo ±10%) na documentação, com aprovação dele.

### Recomendação: não trocar o alvo — nomear o numerário

Manter −1x em dólar como principal; DOWN-BTC só como série separada com demanda nomeada, decidida contra a T15 e junto com o pacote §10. A frase de rotulagem pode entrar já, se aprovada (não aplicada nesta rodada).

### O que o responsável pelo projeto precisa decidir (Tese 24)

1. O produto é **−1x em dólar** (≈−2x em BTC) — confirma e rotula, ou a promessa é em BTC?
2. Série separada **DOWN-BTC** interessa, ou arquiva com T17/T21?
3. Se interessa: puts (T15) ou delta hedge — quem fica com o super-replicado e quem paga o salto duplo?
4. Aprova a **frase de rotulagem** no whitepaper/README já?

---

## Tese 25 — Reserva de suavização intertemporal: o seguro se autofinancia? (tese radical, 2026-12-11)

**Fonte:** `teses-radicais/T25_reserva-suavizacao.md` + `simulation/sim_t25_reserva.py` (stdlib only, self-checks passam; plano do pacote US$ 93.708,98; emboscada +100% na semana 1 zera as duas trilhas). Cenário 38 da simulação principal cruza os mesmos números. **Não é decisão tomada.**

### O que é

Em vez de pré-financiar o fundo de seguro segregando colateral (T22) ou cobrar taxa (Tese 9), reter parte dos ganhos das semanas boas numa reserva em caixa e gastá-la nas semanas ruins (with-profits). SUAVE retém 30% do ganho e cobre 50% da perda; FORTE retém 50% e cobre 100%. Total econômico = H + R.

### Os números já medidos (NAV0 = US$ 90.000, semanal, 52 semanas)

- Lateral volátil +10%/−9,09%: pacote US$ 58.200,46; SUAVE US$ 62.373,44; FORTE US$ 65.313,41. Lateral largo +20%/−16,67%: US$ 15.632,87 vs US$ 20.397,42 / US$ 24.317,68 — a reserva amortece o decaimento onde ele morde.
- Crash −10%/sem ×13: pacote US$ 323.097,62; SUAVE US$ 279.922,07 (−13,4%); FORTE US$ 256.193,90 (−20,7%) — o caixa fora do short cobra exatamente o payoff que o holder comprou.
- Emboscada +100% na semana 1: zero nas três trilhas (a reserva ainda não nasceu — oposto do piso pré-financiado da T22). Crash ×13 e depois +100%: pacote zero, SUAVE deixa US$ 54.971,93, FORTE US$ 80.494,80. Rally +2%/sem ×52: idêntico ao pacote ao centavo (US$ 32.812,03) — quem entra no topo não tem seguro nenhum.
- Ordem importa: crash→rally e rally→crash têm o mesmo pacote (US$ 165.981,77), mas SUAVE difere em US$ 11.550,99 entre as ordens. Após o crash, R/H = 25,19% — entrante novo do mesmo tamanho sem pagar pela reserva corta a cobertura dos antigos pela metade se R for socializada.

### Trade-off

Suavizar não cria dinheiro: é desalavancagem assimétrica pós-ganho (prima da Tese 7/T21) com transferência entre coortes. Se R entrar no preço de mint/resgate, o arbítrio some e resta só a alocação caixa/short; se ficar fora, mint/resgate arbitram e o H exibido mente (crash SUAVE: H US$ 222.945,45 vs total US$ 279.922,07). A favor: financia o seguro sem taxa nova e sem baixar a fronteira como a T22. Contra: cobra o crash, não protege entrante novo, exige regra de coorte desenhada.

### Recomendação: não adotar como seguro mútuo — se o efeito interessa, nomeá-lo

Se amortecer o lateral pagando o crash é desejável, a forma honesta é regra explícita de desalavancagem pós-ganho junto da Tese 7, sem ficção de mutualidade entre coortes. Decidir junto com o pacote §10, a Tese 7 e a T22 (três formas de financiar proteção).

### O que o responsável pelo projeto precisa decidir (Tese 25)

1. Fundo de seguro financiado por retenção de ganhos (T25), taxa (Tese 9), segregação (T22) ou nenhum?
2. Se T25: R precificada no mint/resgate ou mutualizada com transferência declarada?
3. Aceita pagar ~13% do crash (SUAVE) pelo amortecimento lateral?
4. Pós-liquidação com R > 0: reabre com R, paga e encerra, ou piso permanente?
5. Trilha SUAVE no backtest de história real (M9)?

---

---

## Tese 26 — Rebalanceamento por banda de preço: o relógio precisa ser o calendário? (tese radical, 2026-12-11)

**Fonte:** `teses-radicais/T26_banda-de-preco.md` + `simulation/sim_t26_banda.py` (stdlib only, self-checks passam; plano do pacote US$ 93.708,98 em 52 épocas; emboscada +100% zera todas as variantes). Cenário 39 da simulação principal cruza os mesmos números. **Não é decisão tomada.**

### O que é

Trocar o relógio do pacote §10 pelo preço, sem direção (≠ sinal da T18, ≠ escalonamento da T23): a época termina quando o BTC se moveu ±banda desde a âncora, checado no fechamento diário. Variantes: BANDA-5/10/25 com teto de idade de 7 dias, BANDA-10 sem teto, contra o pacote semanal e a régua diária (364 dias).

### Os números já medidos (NAV0 = US$ 90.000, diário, 364 dias)

- Banda estreita é aposta de regime e perde feio: oscilação ±7%/dia faz a BANDA-5 disparar todo dia (US$ 15.996,94 vs pacote US$ 73.799,63); oscilação ±12%/dia faz o mesmo com a BANDA-10 (US$ 745,64 vs US$ 47.654,81). Reancorar no meio da oscilação é o decay em estado puro.
- Banda larga com teto é disjuntor quase grátis: BANDA-25 idêntica ao pacote em 11 dos 14 caminhos, perde só o settle extra na emboscada de +60% (US$ 37.481,00 vs 37.544,09) e salva o rally rápido intrasemana (+10%/dia ×7: US$ 37.745,54 vs pacote US$ 4.901,34, época semanal a +94,9% da âncora). Mesma proteção da T23 sem custo fixo de keeper ×7, mas sem mint/resgate diário.
- Sem teto de idade é a T17 extrema: BANDA-10-ST nunca dispara na oscilação (1 época no ano, US$ 95.013,00) e perde a composição da tendência lenta (queda −0,3%/dia: US$ 253.429,06 vs 273.189,70), com época e fila de mint/resgate sem prazo.
- Gap de +100% zera todas as variantes — banda no fechamento não é stop; banda intradia exigiria keeper vigiando preço (M4).

### Trade-off

A favor (só a versão larga): protege o pior caso do lote semanal sem mudar custo nem promessa nos regimes normais; regra simples, combinável com a T23. Contra: a fronteira entre banda "estreita" e "larga" é empírica — frequência real de oscilação diária acima de cada largura é pergunta do M9; disparo no fechamento executa no preço seguinte (slippage não modelado); banda simétrica vs só-para-cima não separada nestes caminhos.

### Recomendação: banda estreita arquivada; banda larga como disjuntor junto do pacote

Não adotar BANDA-5/10 nem versão sem teto. BANDA-25 (ou largura que o M9 sustentar) como variante do pacote §10, decidida junto dele e contra/com a T23 — segunda tese que o melhora por dentro, depois da T23.

### O que o responsável pelo projeto precisa decidir (Tese 26)

1. Pacote §10 puro, com banda larga como disjuntor, com tranches (T23), ou banda + tranches?
2. Se banda: largura (25%?) e simétrica ou só para cima?
3. Checagem no fechamento diário basta, ou keeper intradia (custo M4)?
4. Medir no M9 a frequência histórica de disparos de cada largura antes de decidir?

## Tese 27 — Short dividido entre venues: a premissa da venue única (tese radical, 2026-12-11)

**Fonte:** `teses-radicais/T27_short-multivenue.md` + `simulation/sim_t27_multivenue.py` (stdlib only, self-checks passam; plano do pacote US$ 93.708,98 em qualquer divisão sem custo fixo; falha sistêmica zera todas). Cenário 40 da simulação principal cruza os números. **Não é decisão tomada.**

### O que é

Dividir o short do pacote §10 em fatias iguais entre 2 (DIV-50) ou 4 (DIV-4) venues independentes, margem segregada por venue, em vez de executar tudo numa venue só (a escolha GMX/Hyperliquid da Tese 4). Não muda alvo, cadência nem promessa — muda quantas contrapartes podem matar o produto de uma vez. Variantes com custo fixo ilustrativo de US$ 5/venue/semana (DIV-50-C/DIV-4-C).

### Os números já medidos (NAV0 = US$ 90.000, semanal, 52 semanas)

- Dividir compra severidade, não média: perda esperada = p do NAV para qualquer divisão (linearidade); sem falha, os caminhos são idênticos ao centavo, e com custo fixo a média piora (plano DIV-50-C US$ 93.178,54 vs ÚNICA US$ 93.708,98; US$ 265,22/ano por venue extra neste NAV, grade ilustrativa). A p=1% (ilustrativo, não estimativa), P(perda total) cai de 1% para 0,01% na DIV-50, mas P(alguma perda) sobe de 1% para 1,99% (DIV-4: 3,94%).
- Falha total de uma venue: ÚNICA zera; DIV-50 guarda US$ 46.854,49 no plano (semana 1 ou 27 — invariância de escala) e US$ 161.548,81 se a falha vem depois do crash; DIV-4 guarda 3/4. Recuperação de 50% da fatia: ÚNICA US$ 46.854,49, DIV-50 US$ 70.281,73. Falha sistêmica zera qualquer divisão — correlação é o limite.
- Halt de 4 semanas de uma venue (não reancora): rally +10%/sem ÚNICA US$ 50.511,64 vs US$ 61.511,87 sem halt, DIV-50 US$ 56.011,75; emboscada +60%/+60% mata a fatia congelada (ÚNICA zero, DIV-50 US$ 7.520,94, DIV-4 US$ 11.281,41).

### Trade-off

A favor: único desenho que sobrevive à morte de uma contraparte sem mudar a promessa −1x; custo proporcional zero; combinável com pacote §10, T23 e T26. Contra: 2–4 adapters/keepers/reconciliações (Tese 4 multiplicada), margem segregada sem cross-margin entre venues, mint/resgate com fatia morta ou congelada não desenhado, funding diferente por venue (M8) faz as fatias derivarem, e mais venues significam eventos menores mais frequentes para explicar. O custo fixo decide pelo tamanho: 0,29%/ano do NAV0 por venue extra na grade ilustrativa, ruído a US$ 9 milhões.

### Recomendação: decisão de escala, junto do pacote e da Tese 4

Não dividir por retorno esperado (não há); dividir, se o critério for sobreviver a um evento de contraparte, a partir do NAV em que o custo fixo real por venue (M4, ainda não medido) virar ruído. DIV-50 como padrão candidato; DIV-4 só com independência real demonstrável entre as 4.

### O que o responsável pelo projeto precisa decidir (Tese 27)

1. Critério: perda esperada (venue única) ou sobrevivência a um evento (dividir)? A partir de que NAV?
2. Se dividir: 2 ou 4 venues? Independência real entre quais pares (chain, oracle, stablecoin, jurisdição)?
3. Fatia morta/congelada: resgate paga só a parte viva, espera recuperação, ou o seguro cobre?
4. Medir custo fixo real por venue (M4) e diferencial de funding entre venues (M8) antes de decidir?

## Tese 28 — Short via empréstimo on-chain com loop: a Tese 6 reaberta sob o pacote §10 (tese radical, 2026-12-11)

**Fonte:** `teses-radicais/T28_emprestimo-com-loop.md` + `simulation/sim_t28_emprestimo.py` (stdlib only, self-checks passam; referência bruta do EMP-1.0 −50%→US$ 135.000/+50%→US$ 45.000; plano do pacote US$ 93.708,98). Cenário 41 da simulação principal cruza os números. **Não é decisão tomada.**

### O que é

A Tese 6 foi arquivada porque, com colateral em BTC, −1x exige short 2x e o pool só empresta ~0,8x. Sob o pacote §10 o colateral é USDC e o short é 1x o NAV: tomar BTC emprestado (`b`×NAV), vender, suprir o produto (loop; teto `E·LTV/(1−LTV)` = 4x o NAV a LTV 80% ilustrativo) alcança −1x com `b = 1`. Variantes EMP-1.0/0.8/0.5, grades ilustrativas `y_b = 5%/ano`, `y_s = 3%/ano`, `LT = 80%`, bônus de liquidação 5% — nenhuma é cotação.

### Os números já medidos (NAV0 = US$ 90.000, semanal, 52 semanas)

- Carry com sinal trocado: líquido do EMP-1.0 é `2·y_s − y_b = +1%/ano` contra funding de +5,6%/ano do pacote — plano US$ 89.497,38 vs US$ 93.708,98 (sem rendimento do colateral: US$ 84.281,99). Empate exige `2·y_s − y_b = 5,6%`. Choque de taxa (30%/ano × 4 semanas) custa US$ 1.708,91 no plano e nada ao pacote.
- Fronteira menor, piso embutido: EMP-1.0 liquida a +60% na época (EMP-0.8 +80%, EMP-0.5 +140%) contra +100% do pacote; a emboscada +70% fecha com residual US$ 28.800,00 (knock-out com piso, primo da T22) contra US$ 28.183,28 do pacote vivo; gap +100% zera EMP-1.0 e pacote, EMP-0.8/0.5 sobrevivem como −0,8x/−0,5x (US$ 25.920,00/US$ 45.215,81).
- Crash −10%/sem×13: EMP-1.0 US$ 308.899,01 vs pacote US$ 323.097,62 — mesmo payoff, carry pior. O que o empréstimo compra (execução síncrona, sem ADL/keeper assíncrono) e o que cobra (escala teto pelo pool, oráculo do pool, resgate desfazendo loop) não estão na tabela.

### Trade-off

A favor: rota síncrona sem venue de derivativo que o registro dava por morta; piso pós-liquidação sem entregar fração a terceiro; combinável com a T27 entre mecanismos. Contra: fronteira +60% vs +100% no −1x cheio, carry estruturalmente pior nas grades ilustrativas, escala limitada pelo wBTC emprestável, risco de contrato/oráculo do pool.

### Recomendação: não substitui o pacote — corrige o registro e fica como fatia/contingência candidata

Com os números de hoje, EMP-1.0 perde em fronteira e carry. O valor é (1) corrigir a Tese 6: "empréstimo não inverte" só vale pré-pacote; (2) candidato a fatia (T27 entre mecanismos) ou contingência se a venue perp virar gargalo, após cotar LTV/taxas/profundidade reais.

### O que o responsável pelo projeto precisa decidir (Tese 28)

1. Corrigir o registro da Tese 6 no relatório de viabilidade ou deixar a T28 como correção ao lado?
2. Cotar pool real (LTV USDC→wBTC, `y_b`, `y_s`, profundidade) antes de arquivar, ou as grades ilustrativas bastam?
3. Se entrar um dia: fatia ao lado do perp, contingência, ou série separada com knock-out nomeado (+60%)?
4. EMP-0.8/0.5 (−0,8x/−0,5x, fronteira +80%/+140%) entra na conversa da T21 ou delta menor segue arquivado?

## Tese 29 — Exposição condicionada ao funding (funding gate): o −1x sempre ligado? (tese radical, 2026-12-11)

**Fonte:** `teses-radicais/T29_funding-gate.md` + `simulation/sim_t29_funding_gate.py` (stdlib only, self-checks passam; plano do pacote US$ 93.708,98). Cenário 42 da simulação principal cruza os números. **Não é decisão tomada.**

### O que é

Quantifica o monitor da Tese 5 ("se o funding virar persistentemente negativo, reduzir exposição ou trocar de venue", nota M2): GATE-0/GATE-10 desligam a exposição e MEIA a reduz a 0,5x quando a média móvel de 4 semanas do funding fica abaixo do limiar (histórico inicial +5,6%/ano, baseline 2026). Grades de regime (−20%, +30% etc.) são ilustrativas, não medições. A premissa questionada é o −1x sempre ligado — e o problema é a correlação do M8: funding negativo vem tipicamente no crash, quando o hedge paga.

### Os números já medidos (NAV0 = US$ 90.000, semanal, 52 semanas)

- Plano com funding negativo: o gate salva — a −20%/ano, GATE-0 US$ 89.599,96 vs pacote US$ 72.512,68 (expõe 1 semana, o atraso da média); a −5,6%/ano, US$ 89.601,85 vs US$ 83.777,15. GATE-10 nunca dispara a −5,6/−10%/ano (igual ao pacote): limiar tolerante é decisão de cauda, não de carry.
- Crash/queda com funding negativo (M8): o gate desliga o hedge — crash −10%/sem×13 a −20% de funding: GATE-0 US$ 101.280,89 vs pacote US$ 304.807,91, MEIA US$ 177.456,97; queda lenta −2%/sem a −10%: GATE-0 US$ 93.199,22 (caixa parado o ano inteiro) vs US$ 224.928,53. A economia de carry no plano é comprada com o payoff do crash.
- Só ganha no regime perverso (rally +2%/sem com funding −10%: US$ 86.019,54 vs US$ 27.980,14 — o regime que o M8 diz ser o menos típico) e perde no whipsaw pelo próprio atraso (funding −20/+20% em blocos de 4 semanas: GATE-0 US$ 86.439,69 vs pacote US$ 87.219,96, 13 trocas de estado).

### Trade-off

A favor: regra pré-comprometida contra sangrar funding com BTC parado, sem keeper discricionário. Contra: holder de −1x recebe 0x/−0,5x justamente no crash (mudança de promessa), sinal atrasado que persegue regime, e a alternativa da própria Tese 5 — trocar de venue/mecanismo (T27, T20, T28, T19) — preserva o −1x e não foi comparada aqui.

### Recomendação: não adotar no produto principal — quantifica a Tese 5, não a executa

"Reduzir exposição se o funding virar" não é proteção neutra, é troca de produto. Proteção de regime, se houver, pelos candidatos que preservam −1x; decidir junto com o pacote §10, a Tese 5 e a T27, após o M9 medir frequência/duração/correlação dos regimes.

### O que o responsável pelo projeto precisa decidir (Tese 29)

1. A promessa −1x admite desligar/reduzir por funding, ou exposição é inegociável e regime se resolve trocando de venue/mecanismo?
2. Se admitir: série separada nomeada ou regra do produto principal com rótulo explícito?
3. Limiar/janela só depois do M9 medir regimes, ou arquivar já pela assimetria crash/plano?
4. MEIA entra na conversa da T21 como redução condicionada, ou redução só por volatilidade?

## Tese 30 — Swing pricing / taxa anti-diluição: quem paga o custo do fluxo? (tese radical, 2026-12-11)

**Fonte:** `teses-radicais/T30_swing-pricing.md` + `simulation/sim_t30_swing.py` (stdlib only, self-checks passam). Cenário 43 da simulação principal cruza os números. **Não é decisão tomada.**

### O que é

Questiona a taxa fixa de mint/resgate de 0,05%–0,1%: desmontar uma fração `q` do vault custa `claim·(s + k·q)` (`s = 0,10%`, `k` ilustrativo 1% calmo / 5% estresse, BTC parado para isolar o fluxo) e, sob taxa fixa, o excedente é socializado para quem fica. SWING cobra o custo do fluxo (quem fica fica inteiro); TETO limita o ajuste a 1% do claim; LOTE compensa mint contra resgate na mesma época (netting). Nenhum `k` é cotação — em US$ 90 mil nada disso morde; é tese de escala, e a escala é o M4.

### Os números já medidos (NAV0 = US$ 90.000, DOWN = US$ 100; "fica" = NAV/token após o evento)

- Fluxo pequeno não precisa de swing: resgate de 10% no estresse deixa quem fica a US$ 99,94 sob FLAT; sangria de 5%/semana ×52 deixa US$ 99,32. O problema é quadrático em `q`.
- Fluxo grande sob FLAT é transferência: resgate de 90% no estresse deixa quem fica a **US$ 59,50** (−40,5% sem o BTC se mover) vs US$ 100,00 no SWING e US$ 67,60 no TETO de 1% — teto devolve o custo a quem fica justamente no evento extremo. No calmo (k=1%), 90% ainda deixa 91,90. Mint de +200% do NAV no estresse dilui quem já estava para 97,78 (SWING: 100,00).
- Corrida 9×10% no estresse: SWING mantém quem sobra a 100,00 (FLAT 95,56; TETO 97,88), mas o primeiro ainda recebe 99,40/token e o último 97,40 — swing protege quem não correu, não remove o prêmio de correr (preço único por época no lote removeria).
- Netting é o ganho grátis: resgate 50% + mint 50% na mesma época no estresse custam US$ 1.965,00 brutos (2,18% do NAV) separados e US$ 0 compensados — o lote semanal do pacote §10 já permite, sem mudar promessa.

### Trade-off

A favor: quem fica não paga pelo fluxo dos outros; remove a transferência oculta que premia a corrida; compõe com o lote (netting primeiro, swing sobre o líquido). Contra: quebra o teto de 0,1% no evento grande (resgate de 90% no estresse paga 4,6% de ajuste — tem de ser promessa explícita); exige estimar o custo antes de executar (erro/governança do parâmetro viram superfície nova); em escala pequena é complexidade sem benefício; preço de resgate variável complica substância jurídica e comunicação.

### Recomendação: netting já no desenho do lote; swing como gatilho de escala pré-comprometido

Compensar mint contra resgate no lote semanal do pacote §10 sem mudar promessa. Swing só acima de limiar de fluxo líquido por época (ex.: 10% do NAV, onde a erosão medida é de centavos), sem teto ou com teto alto; limiar e `k` só com número depois do M4 medir impacto real. Decidir junto com o pacote §10 e a Tese 4.

### O que o responsável pelo projeto precisa decidir (Tese 30)

1. Netting de mint/resgate no lote semanal entra no pacote §10 como desenho, ou fluxo é sempre bruto?
2. A promessa admite ajuste anti-diluição acima de limiar de fluxo (quebrando o teto de 0,1% só no evento grande), ou taxa fixa é inegociável?
3. Se admitir: sem teto, teto alto, ou preço único por época para todos os fluxos do lote?
4. Limiar/`k` só após o M4, ou arquivar até haver escala em que `q` grande seja plausível?

## Tese 31 — Front-running do rebalanceamento: o trade previsível precisa sair na hora marcada? (tese radical, 2026-12-11)

**Fonte:** `teses-radicais/T31_frontrun-rebalanceamento.md` + `simulation/sim_t31_frontrun.py` (stdlib only, self-checks passam). Cenário 44 da simulação principal cruza os números. **Não é decisão tomada.**

### O que é

O lote semanal reancora em horário conhecido com delta determinístico (`2·|r|` do NAV da âncora; NAV e preço públicos) — front-running/MEV era lacuna registrada sem número. Custo do trade `N·(s + (i+f)·q)`, `q = N/NAV da âncora`, `s = 0,015%` maker (fato do repo), `i = f = 1%` ilustrativos (M4 decide; em US$ 90 mil nada morde). Variantes: FIXO (atual), PRIVADO (sem extração, com impacto), ALEAT (sorteio em janela de 1 dia, extração a 25%), TWAP7 (7 fatias em 24h), LEILÃO/RFQ (spread fixo ilustrativo de 0,10% do nocional), régua SEM_FR (só `s`).

### Os números já medidos (NAV0 = US$ 90.000, 52 semanas, funding +5,6%/ano)

- Previsibilidade custa onde o delta é grande: no plano, todas as variantes a menos de US$ 5 uma da outra; no volátil (+10%/−9,09% sem), FIXO US$ 56.846,91 vs régua US$ 59.044,05 (custo total US$ 2.704,83, extração US$ 1.301,53 = 1,45% do NAV0/ano nas grades; turnover US$ 678.434,44 = 7,5× o NAV0). Emboscada +60%: um único trade previsível de US$ 112.256,35 (`q = 120%`) custa US$ 2.607,06 (extração US$ 1.295,11), FIXO US$ 35.406,59 vs régua US$ 38.140,40.
- Defesa com atraso é aposta de regime, não execução: ALEAT/TWAP7 vencem o volátil (US$ 61.684,55/US$ 62.818,53, acima da régua — atraso em reversão mantém o short do lado certo) e perdem do FIXO em toda tendência apesar de pagarem menos por trade (crash TWAP7 US$ 322.606,30 vs FIXO US$ 325.045,33; rally rápido ALEAT US$ 44.916,71 vs US$ 45.258,57).
- Defesa imediata compra o que promete: PRIVADO entre FIXO e régua em todo caminho (volátil US$ 57.935,46; emboscada US$ 36.775,08) sem tocar a exposição, se a venue suportar; LEILÃO melhor com `q` grande (emboscada US$ 38.041,87; crash US$ 327.265,88) e pior com `q` pequeno (lateral ±2% US$ 93.075,26, abaixo do FIXO US$ 93.086,15) — spread fixo cobra também sem tamanho.

### Trade-off

A favor de tratar: extração é transferência pura, cresce com `q²` e morde no evento extremo. Contra: PRIVADO cria canal opaco num produto de verificabilidade e depende da venue; LEILÃO reintroduz contraparte principal; ALEAT exige sorteio verificável e muda exposição na janela de 1 dia; TWAP7 assume decaimento de impacto em horas não medido. Em US$ 90 mil, complexidade sem benefício — desenho para quando a escala chegar (lógica da T30).

### Recomendação: sem atraso; defesa imediata com gatilho de tamanho, se a escala chegar

Atraso fora como defesa (troca extração por aposta de regime não declarada); aleatoriedade só em janela curta o bastante para a deriva ser ruído, medida antes. Acima de limiar de `q`, LEILÃO ou PRIVADO conforme a venue da Tese 4; abaixo, FIXO. Limiar e grades só após M4 (impacto/extração reais) e M9 (turnover por regime). Decidir junto com o pacote §10 e a Tese 4.

### O que o responsável pelo projeto precisa decidir (Tese 31)

1. Defesa com atraso fora, ou janela curta de sorteio entra mesmo mudando a exposição um pouco?
2. Acima de limiar de `q`: leilão/RFQ, fluxo privado, ou previsibilidade pública inegociável e extração aceita?
3. Limiar/grades só após M4+M9, ou arquivar até haver escala?

4. Verificabilidade pública de horário/tamanho é parte da promessa (argumento contra PRIVADO/ALEAT)?


## Tese 32 — Contrato inverso (margem em BTC): a fronteira de +50% é do desenho ou da moeda da margem? (tese radical, 2026-12-11)

**Fonte:** `teses-radicais/T32_contrato-inverso.md` + `simulation/sim_t32_inverso.py` (stdlib only, self-checks passam). Cenário 45 da simulação principal cruza os números. **Não é decisão tomada.**

### O que é

O C1 (liquidação a ~+50%/período) vale porque a margem do short é fixa em dólar nas venues candidatas. O pacote §10 dobra a fronteira para ~+100% trocando o colateral para USDC (despeg cenário 25, swap cenário 26, identidade BTC perdida). A T32 simula o contrato que a T20 deixou fora do modelo: perp inverso coin-margined, short 2x em contratos dólar com margem e liquidação em BTC. A identidade: equity em BTC `= 2·P0/P − 1`, em dólar exatamente `2·P0 − P` (o NAV do modelo; −50% ⇒ 3 BTC, +50% ⇒ 0,3333 BTC, +100% ⇒ zero), resgate em BTC da própria margem, sem swap. A perda em BTC encolhe quando o preço sobe, então a equity só zera a +100% (+98% com margem de manutenção ilustrativa de 1% do nocional; o pacote com o mesmo `mm` liquidaria a +98,02%).

### Os números já medidos (NAV0 = US$ 90.000, semanal, 52 semanas, funding +5,6%/ano salvo onde dito)

- Sem liquidação, linear2 e inverso2 são idênticos ao centavo (plano US$ 97.567,75; volátil US$ 60.644,04; crash US$ 335.975,27) nas mesmas grades ilustrativas — o formato muda fronteira e moeda da margem, não o payoff. O diferencial de carry contra o pacote (plano US$ 93.708,98; funding −20%: inverso US$ 58.370,57 vs pacote US$ 72.512,68) assume a mesma taxa de funding sobre 2x de nocional; funding inverso é outro mercado, não cotado — é grade, não achado.
- Emboscada/spike de +60% numa semana: linear2 zero, inverso2 US$ 39.152,99 (fechamento) e US$ 97.567,75 (spike intra-semana que reverte, fechamento plano); pacote US$ 37.544,09/US$ 93.708,98. Despeg de −13% só toca o pacote (US$ 81.526,81; inverso intacto).
- Borda: +99% mata o inverso com `mm = 1%` e deixa o bruto com US$ 1.183,40; +100% mata todos. Fronteira honesta ~+98%, igual à do pacote com o mesmo `mm`.

### Trade-off

A favor: resolve o C1 mantendo lastro/resgate em BTC, sem despeg nem swap, payoff −1x exato. Contra: perp inverso líquido é sobretudo centralizado (custódia/KYC, margem em BTC fora do vault, ADL/quebra da venue) e escasso on-chain; nenhuma venue cotada (taxa, funding, `mm`, profundidade — M4); base índice da venue vs oráculo e mint/resgate com margem custodial não desenhados. É a objeção da T20 (venue centralizada) com a margem em BTC.

### Recomendação: formato provado, venue não — corrigir a conversa do pacote e cotar antes de desenhar

A troca "fronteira +100% exige colateral USDC" é falsa em geral: exige margem que valorize com o BTC ou nocional 1x. Não adotar sem cotar venue inversa real; decidir contra o pacote §10 e a Tese 4, com fatia T27/contingência como formas possíveis se a venue existir.

### O que o responsável pelo projeto precisa decidir (Tese 32)

1. A identidade "lastreado em BTC" vale cotar venue inversa (provavelmente centralizada), ou o pacote USDC já resolveu o C1 a preço aceito?
2. Custódia da margem em BTC (KYC, ADL, quebra) é aceitável em alguma forma — série nomeada, fatia, contingência — ou inegociável como na T20?
3. Cotar funding/taxa/`mm`/profundidade reais antes de decidir, ou arquivar pelas grades?
4. Se entrar um dia: época semanal como o pacote, ou a fronteira maior reabre a diária?

## Tese 33 — Recapitalização contingente (capital standby): a fronteira precisa ser terminal? (tese radical, 2026-12-11)

**Fonte:** `teses-radicais/T33_recapitalizacao-contingente.md` + `simulation/sim_t33_recap.py` (stdlib only, self-checks passam). Cenário 46 da simulação principal cruza os números. **Não é decisão tomada.**

### O que é

Capital standby pré-comprometido em escrow injeta caixa como margem quando a equity cai a 25% da âncora semanal (+75% na semana, pacote 1x), restaurando a equity a 100% da âncora em troca de DOWN recém-emitido, **sem redimensionar o short** até o lote seguinte: a fronteira da semana estende de +100% para +175% (`E(x) = E_a·(2−x) + 0,75·E_a` zera em `x = 2,75`) e o delta original é preservado, ao preço de alavancagem temporária de 1,75x. Métrica por token do holder original (900 DOWN) — injeção justa dilui a fração, não o preço. Régua honesta: BANDA75 (reancora a +75%, família T26, sem capital novo); recap que redimensiona reproduz a banda menos taxa/desconto. Grades ilustrativas: teto US$ 90.000 (1x NAV0), taxa de compromisso 2%/ano sobre o teto, desconto de emissão 0%/20%.

### Os números já medidos (900 DOWN originais, semanal, 52 semanas, funding +5,6%/ano)

- Sem gatilho é só custo: plano RECAP US$ 91.872,85 vs pacote/banda US$ 93.708,98 (arrasto US$ 1.836,13/ano); volátil/crash/rally lento/+74% pagam a taxa e não recebem nada.
- Continuação: a banda vence o recap em todo caminho — +90% banda US$ 21.490,57 vs justo US$ 19.457,91, desc20 US$ 16.385,61 (pacote US$ 9.461,65); +120% banda US$ 17.479,99 vs justo US$ 12.437,30 (pacote zero); +90% depois crash banda US$ 74.096,97 vs justo US$ 68.086,96.
- Reversão é o único caminho em que o recap vence: spike intra-semana +120% que reverte — justo US$ 40.519,74, desc20 US$ 34.121,88, banda US$ 33.522,29, pacote zero.
- Teto finito: +200% (fechamento ou spike) consome os US$ 90.000 em dois disparos e morre igual ao pacote; a banda sobrevive (US$ 6.785,13/US$ 33.522,29). Duas emboscadas +90% esgotam o teto (justo US$ 3.403,71 vs banda US$ 4.928,50).
- O standby injeta US$ 67.500 e recebe 2.700/3.375 DOWN: valem US$ 58.373,73/US$ 61.446,04 no +90%, US$ 121.559,22/US$ 127.957,05 no spike que reverte, zero no +200% — compra DOWN em distress (aposta de reversão), não vende seguro neutro; 2%/ano não precifica essa cauda.

### Trade-off

A favor: sobrevive ao spike sem forçar buyback do short em estresse (T31), preserva tamanho/franquia, devolve mais na reversão. Contra: dominado pela banda em toda continuação (aposta de reversão embutida, não proteção), taxa em todo ano sem gatilho, teto finito morre no evento maior, −1x suspenso para 1,75x na semana do gatilho, provedor inexistente hoje e não cotado (identidade/conflito/substância jurídica por desenhar), injeção instantânea é hipótese (gap/latência fora do modelo).

### Recomendação: não adotar como defesa do holder — banda domina; recap só por franquia/execução com provedor cotado

Decidir junto com o pacote §10, a T26 e a Tese 7. Se um dia entrar, nome honesto de série separada, não −1x puro.

### O que o responsável pelo projeto precisa decidir (Tese 33)

1. Defesa intra-semana para o holder (banda) ou para a franquia/execução (recap)?
2. −1x suspenso para 1,75x na semana do gatilho é aceitável em série nomeada, ou exposição é inegociável?
3. Cotar provedor standby real antes de arquivar, ou as grades bastam?
4. Se entrar: teto/gatilho/desconto definidos por governança, provedor ou regra fixa?

## Tese 34 — Preço de referência da âncora (spot vs TWAP/mediana/clamp): a âncora precisa ser um instante? (tese radical, 2026-12-11)

**Fonte:** `teses-radicais/T34_ancora-twap-clamp.md` + `simulation/sim_t34_ancora.py` (stdlib only, self-checks passam). Cenário 47 da simulação principal cruza os números. **Não é decisão tomada.**

### O que é

O nocional do short semanal é `q = E/A`: se o preço de referência `A` desvia do verdadeiro `P0` no instante do lote (wick do feed, hora ilíquida, manipulação do instante conhecido — primo da T31 no oráculo), a alavancagem da semana inteira vira `L = 1/(1+e)`, `e = A/P0 − 1`, e a fronteira vira `+100%·(1+e)`. A pausa por divergência Chainlink/Pyth >1% não cobre os dois feeds wickando juntos. Variantes: SPOT, TWAP24 (wick diluído `w/24`, atraso em tendência), MEDIANA24 (wick eliminado, atraso ~12h) e CLAMP2 (spot limitado a ±2% em torno do TWAP24).

### Os números já medidos (semanal, 52 semanas, funding +5,6%/ano)

- Sem wick, CLAMP2 = SPOT ao centavo em todos os caminhos (plano US$ 93.708,98, volátil US$ 58.200,46, crash US$ 323.097,62); TWAP24/MEDIANA24 cobram atraso em tendência (crash US$ 320.433,30/US$ 320.436,62; rally lento US$ 32.766,38 vs US$ 32.812,03) e ganham no volátil (US$ 60.187,73) — aposta de reversão embutida, não precisão.
- Wick único +10% antes do crash: spot US$ 320.401,27, clamp US$ 322.395,40 (acima de TWAP/MEDIANA, sem carregar atraso depois); −10% antes do rally: spot US$ 44.311,05, clamp US$ 44.736,71. No plano o wick custa só US$ 9,17 — erro de âncora só morde com movimento depois.
- Extremo decide vida/morte nos dois sentidos: −30% antes de +80% mata o spot (fronteira +70%), clamp guarda US$ 16.330,64 (mediana US$ 18.823,33); +30% antes de +90% faz o spot o melhor (US$ 28.880,07) por desalavancagem acidental. Defesa de âncora remove variância de `L`, não cria ganho esperado.
- Wick sistemático vira outro produto: +10%/semana no volátil spot US$ 61.696,06 (0,909x permanente); −10%/semana spot US$ 53.893,73 (1,111x) vs clamp US$ 59.250,55.

### Trade-off

A favor do clamp: custo zero nos caminhos normais, corta o erro grande sem atraso permanente, fronteira protegida de wick. Contra: exige TWAP24 confiável on-chain (custo/superfície nova; clamp pode ser puxado arrastando a janela), limiar de 2% é grade e conversa mal com a pausa de divergência de 1%, e wick de ±10–30% em BTC com feed mediano é estresse, não medição — o `e` real pode ser pequeno demais para importar.

### Recomendação: sem TWAP/mediana puros; clamp2 só após medir o erro real de âncora (M9) e reconciliar com a pausa da Tese 4

Se o `e` real na hora do lote ficar sempre <0,5%, arquivar por irrelevância medida. Decidir junto com o pacote §10 e a Tese 4.

### O que o responsável pelo projeto precisa decidir (Tese 34)

1. Medir o erro real de âncora junto do M9 antes de desenhar defesa, ou clamp por precaução?
2. Limiar do clamp (2%?) vs pausa de divergência de 1%: substitui, complementa ou conflita?
3. Quem fornece o TWAP24 e qual custo/superfície de manipulação é aceitável?
4. Hora fixa conhecida (T31) + âncora spot é combinação aceitável?

## Tese 35 — Liveness do keeper: o lote semanal precisa acontecer na hora? (tese radical, 2026-12-12)

**Fonte:** `teses-radicais/T35_liveness-keeper.md` + `simulation/sim_t35_keeper.py` (stdlib only, self-checks passam). Cenário 48 da simulação principal cruza os números. **Não é decisão tomada.**

### O que é

O pacote §10 assume que alguém executa o lote toda semana. Se o keeper faltar, `q` congela e a alavancagem deriva: `L = (1+r)/(1-r)` desde a âncora (+50% → 3x; −50% → 0,333x). A fronteira continua +100% acumulado, mas sem reâncora é alcançada por composição de semanas comuns. Variantes: SEMANAL (régua), MISS1 (falta na semana 1, volta na 2), FLAT1 (dead-man switch fecha o short, sem exposição na semana 2), BOUNTY (terceiro permissionless executa por recompensa ilustrativa de 0,1% do NAV) e ATRASO2/4 (falha crônica, rebalanceia a cada 2/4 semanas).

### Os números já medidos (semanal, 52 semanas, funding +5,6%/ano)

- Falha isolada em semana calma é barata (plano: MISS1 US$ 93.736,96, acima do semanal US$ 93.708,98 por economizar um settle; BOUNTY US$ 93.615,34) — o custo é condicional ao caminho seguinte.
- Continuação de alta mata: +50%/+50% MISS1 zero vs SEMANAL US$ 23.477,69; +10% + emboscada +90% MISS1 zero vs US$ 8.516,51. FLAT1 sobrevive (US$ 46.854,43 / US$ 84.257,40) por estar fora do mercado — e por isso perde no crash (US$ 293.437,75 vs US$ 323.097,62; −50%/−50%: US$ 140.361,84 vs US$ 210.693,97, MISS1 US$ 163.838,18).
- Reversão premia a falha: +50% depois −33,3% MISS1 US$ 93.787,34 vs SEMANAL US$ 62.523,05; −50% depois +90% US$ 98.363,35 vs US$ 14.187,39. Defender contra a falha é escolher exposição, não remover risco.
- Falha crônica vira outro produto: ATRASO2/4 ganham no plano (US$ 94.439,24 / US$ 94.802,24) e apagam o decay no volátil (US$ 94.703,54 vs US$ 58.200,46 — alvo quinzenal/mensal disfarçado, família T17), perdem em toda tendência (crash US$ 294.150,56 / US$ 251.768,07) e morrem no +50%/+50%.

### Trade-off

A favor do bounty permissionless escalonado: única defesa que preserva o −1x, custo condicional ~0,1%. Contra: recompensa/gás reais não cotados, MEV na corrida do resgate (T31), e em NAV pequeno 0,1% pode não pagar o gás. FLAT1 protege a fronteira mas desliga o hedge (primo da T29) e exige quem feche o short — se ninguém executa o lote, quem executa o fecho?

### Recomendação: liveness desenhada no pacote §10 (lote permissionless + bounty escalonado), custo real medido no M4

Dead-man FLAT só se o fechamento for executável por caminho mais simples que o lote. Decidir junto com o pacote §10 e a Tese 4.

### O que o responsável pelo projeto precisa decidir (Tese 35)

1. Lote permissionless com bounty escalonado no desenho, ou keeper único basta no início?
2. Teto da recompensa (% do NAV) e quem paga: NAV, reserva ou taxa?
3. Dead-man switch aceitável sabendo que desliga o hedge — e quem executaria o fecho?
4. Mint/resgate durante a falha: fila congela, precifica com L derivado ou pausa (Tese 4)?

## Tese 36 — Reâncora assimétrica: reancorar nos dois sentidos é necessário? (tese radical, 2026-12-12)

**Fonte:** `teses-radicais/T36_reancora-assimetrica.md` + `simulation/sim_t36_assimetrica.py` (stdlib only, self-checks passam). Cenário 49 da simulação principal cruza os números. **Não é decisão tomada.**

### O que é

O pacote §10 reancora toda semana nos dois sentidos. Reancorar depois de perder mantém a fronteira a +100%; reancorar depois de ganhar compõe o ganho e expõe o NAV inteiro ao rebote (`q` congelado após −50% deixa `L = 0,333x`, fronteira +300%). Variantes: SIMETRICO (régua), SO_ALTA (reancora só após semana de alta do BTC — desalavanca sempre, realavanca nunca), SO_QUEDA (só após queda), ALTA_OU_4SEM (SO_ALTA com teto de 4 semanas) e LIMIAR (+5%/−8%, sem teto de tempo).

### Os números já medidos (semanal, 52 semanas, funding +5,6%/ano)

- SO_ALTA apaga quase todo o decay (volátil US$ 92.498,78 vs SIMETRICO US$ 58.200,46; ±7% US$ 93.411,41 vs US$ 73.799,63) e metade do crash (US$ 158.806,90 vs US$ 323.097,62; queda lenta US$ 151.673,85 vs US$ 262.128,12) — exposição menor após ganhos (família T17/T35), não eficiência. Defesa contra alta preservada (+50%/+50% US$ 23.799,54; rally lento idêntico US$ 32.812,03) e rebote −50%/+90% US$ 99.711,77 vs US$ 14.187,39.
- SO_QUEDA vence crash (US$ 326.623,53) e reversão (US$ 95.073,02), mas morre por composição no +50%/+50%, na emboscada e no rally lento +2%×52 — a falha crônica da T35 escolhida. Arquivável.
- ALTA_OU_4SEM compra de volta parte do crash (US$ 251.768,07; queda lenta US$ 249.185,92) mantendo volátil/rebote do SO_ALTA. O teto é a régua que troca decay por composição.
- LIMIAR sem relógio captura o crash (US$ 326.623,53) mas morre no rally lento (+2% nunca dispara +5%), volta ao decay cheio no volátil (US$ 58.200,46 = SIMETRICO) e perde o rebote (US$ 14.381,88).

### Trade-off

A favor de série defensiva nomeada (SO_ALTA com teto): fronteira crescente após ganhos, decay menor, rebote sobrevivível. Contra: após ganhar não é mais −1x (`L` 0,333x após −50%; mint nesse estado compra exposição menor pelo NAV cheio — coortes), payoff do crash cai pela metade sem teto, e simétrico vs assimétrico é aposta de regime (tendência ~2x para o simétrico, reversão ~7x contra), não melhoria.

### Recomendação: pacote §10 simétrico intocado; assimétrico só como série defensiva nomeada com teto de tempo, rotulada como exposição decrescente

Arquivar SO_QUEDA e limiar sem teto. Decidir junto com o pacote §10, a T17 e a Tese 7 — as três mexem em `L(t)` e pedem modelo único antes de combinar.

### O que o responsável pelo projeto precisa decidir (Tese 36)

1. Série defensiva assimétrica interessa, ou −1x simétrico ou nada?
2. Teto de tempo (4 semanas?) medido no M9; mint com `L < 1` precifica como?
3. SO_QUEDA e limiar sem teto arquivados?
4. Modelo único de `L(t)` com T17/Tese 7 antes de combinar?

## Tese 37 — Coortes transitórias: quem entra no meio da época compra −1x? (tese radical, 2026-12-12)

**Fonte:** `teses-radicais/T37_coortes-transitorias.md` + `simulation/sim_t37_coortes.py` (stdlib only, self-checks passam). Cenário 50 da simulação principal cruza os números. **Não é decisão tomada.**

### O que é

O pacote §10 evita a pergunta com lote semanal, mas mint contínuo no token fungível entrega ao entrante a alavancagem derivada da época (`L_eff` = média ponderada entre o `L` do incumbente e 1x) e dilui o incumbente em direção a 1x sem ele pedir — a lacuna "mint/resgate com `L ≠ 1` (coortes)" registrada nas T17/T23/T35/T36. Variantes: FUNGIVEL (mint contínuo pro-rata), TRANSITORIA (coorte com âncora própria, −1x exato, funde ao fungível na reâncora seguinte; settle extra 0,03% + US$ 5 fixos ilustrativos por coorte), LOTE (espera a reâncora, pacote §10) e VINTAGE (coorte permanente sem custo, teto teórico). Entrante de US$ 90.000 após `r1`, depois `r2` até o fim da época e 50 semanas planas.

### Os números já medidos

- Entrada após +50% (`L_eff = 1,667x`): continuação +50% FUNGIVEL US$ 15.757,18 vs TRANSITORIA US$ 46.851,83; reversão −33,3% US$ 145.667,55 vs US$ 124.770,34. Entrada após −50% (`L_eff = 0,6x`): continuação −50% US$ 121.656,56 vs US$ 140.354,04 (hedge de menos quando a demanda por proteção aparece); rebote +90% US$ 43.086,77 vs US$ 9.450,95 (a diluição protege). Emboscada após +10%: US$ 603,66 vs US$ 9.450,95.
- Incumbente transferido sem consentir no fungível: resgatado no +50%/+50% (US$ 7.878,59 vs zero intocado), cobrado na reversão (US$ 72.833,78 vs US$ 93.686,61) e no rebote (US$ 64.630,16 vs US$ 98.262,62). Transitória/lote: intocado por construção.
- Custo da transitória ≈ US$ 36–50 sobre US$ 90.000 (VINTAGE − TRANSITORIA); num aporte de US$ 900 os US$ 5 fixos são 0,56% — o parâmetro é o mint mínimo. LOTE: US$ 93.563,54 em todo caminho (honesto, perde o `r2` inteiro).

### Trade-off

A favor da transitória se mint contínuo for requisito: −1x exato, incumbente intocado, fragmentação de no máximo uma época, conversão por razão de NAV na reâncora. Contra: contabilidade por coorte no contrato, receipt/resgate intra-época por desenhar, mint mínimo pelo custo fixo, superfície nova para a reconciliação da Tese 4. Difere da T23 (tranches do relógio, mint compra `L_eff` do agregado).

### Recomendação: lote do pacote §10 intocado; mint contínuo só com coorte transitória, nunca fungível silencioso com `L_eff` derivado

Decidir junto com o pacote §10, a T23 e a Tese 4.

### O que o responsável pelo projeto precisa decidir (Tese 37)

1. Mint contínuo é requisito, ou lote semanal basta?
2. Se contínuo: coorte transitória com fusão na reâncora, ou `L_eff` fungível declarado?
3. Receipt transferível/resgatável no meio da época, ou só na reâncora?
4. Mint mínimo a partir do custo fixo por coorte (medir no M4)?

## Tese 38 — Composabilidade: DOWN como colateral em loop de empréstimo (tese radical, 2026-12-12)

**Fonte:** `teses-radicais/T38_loop-composabilidade.md` + `simulation/sim_t38_loop.py` (stdlib only, self-checks passam). Cenário 51 da simulação principal cruza os números. **Não é decisão tomada.**

### O que é

Questiona a premissa de que o DOWN é ativo terminal: ERC-20 transferível é componível, e o holder pode loopar DOWN como colateral de empréstimo (toma USDC, compra mais DOWN). O vault continua solvente com fronteira +100%/semana, mas a do holder desaba: exposição efetiva `−1/(1−l)` e liquidação numa alta semanal de `r_liq = 1 − l/LTV_liq` (grades: `LTV_liq` 85%, dívida 8%/ano, desconto de liquidação 2% — nenhum mercado aceitou DOWN). Variantes SEM_LOOP (régua, pacote §10), LOOP50/LOOP67/LOOP75 com re-alavancagem semanal ao LTV alvo. Difere da T28 (loop dentro do vault para montar o short): aqui o loop é do holder e o vault nem fica sabendo.

### Os números já medidos

- Limiares de liquidação: LOOP50 +41,18%/semana, LOOP67 +21,57%, LOOP75 +11,76% — semana comum de alta, não emboscada. Uma semana de +15% já liquida o LOOP75 (preserva US$ 41.294,12 vs SEM_LOOP US$ 79.667,76); liquidado no limiar preserva 15,29%/30,59%/45,88% da equity (LTV maior liquida mais cedo e preserva fração maior, mas dispara muito mais) e sai do mercado: na reversão +50%/−33,3% LOOP75 US$ 41.294,12 vs SEM_LOOP US$ 62.523,05.
- O decay mata sem liquidar: volátil (+10%/−9,09% sem) não liquida ninguém e mesmo assim SEM_LOOP US$ 58.200,46, LOOP50 US$ 20.969,56, LOOP67 US$ 4.285,22, LOOP75 US$ 445,45. Alta lenta +2%/sem ×52: LOOP75 US$ 1.083,33 vs US$ 32.812,03.
- Carry negativo no plano: SEM_LOOP US$ 93.708,98, LOOP50 US$ 90.072,03, LOOP75 US$ 83.208,58 — dívida a 8%/ano come o funding de 5,6%/ano; equilíbrio perto do LTV 50% nas grades.
- Crash amplifica ao teto aritmético: LOOP75 US$ 6.634.119,93 vs SEM_LOOP US$ 323.097,62 — exige capacidade de empréstimo/mint crescendo junto, não medido (M4); não é resultado alcançável prometido.

### Trade-off

A favor de tratar: basta um mercado listar DOWN com LTV generoso e oráculo de NAV puro para a liquidação forçada vender DOWN na alta e pressionar o desconto de quem não está em loop (efeito sistêmico fora do modelo). Publicar tabela LTV → exposição/limiar/decay é barato. Contra: restringir transferência para impedir loop quebra a composabilidade e não impede wrapper; emissor não controla mercado permissionless.

### Recomendação: não restringir transferência; documentar e, se listar, LTV conservador com oráculo ciente do desconto

Decidir junto com o pacote §10 (a fronteira contornada é a dele) e a Tese 4 (oráculo).

### O que o responsável pelo projeto precisa decidir (Tese 38)

1. Composabilidade é feature, risco documentado, ou motivo para restringir transferência?
2. Tabela pública LTV/exposição/limiar no whitepaper/README, com que grades?
3. Listagem negociada só com LTV conservador e oráculo com desconto, ou nenhuma listagem endossada?
4. Medir taxa/LTV reais comparáveis (M4) e frequência de semanas +12%/+22%/+41% (M9) antes?

## Tese 39 — DOWN como hedge de carteira: estático vs. rebalanceado (tese radical, 2026-12-12)

**Fonte:** `teses-radicais/T39_hedge-carteira.md` + `simulation/sim_t39_hedge.py` (stdlib only, self-checks passam). Cenário 52 da simulação principal cruza os números. **Não é decisão tomada.**

### O que é

Questiona avaliar o DOWN sozinho: o comprador natural pode ser quem já tem BTC e não quer vender, e para ele importa a carteira BTC + DOWN (US$ 180.000 = 1 BTC + US$ 90.000 de caixa, 52 semanas, retorno do DOWN = pacote §10). O −1x parado não é hedge: o nocional compõe contra o BTC. Variantes SEM_HEDGE e VENDER (réguas), H50/H100 estático e rebalanceado semanalmente ao `h` alvo (taxa de ajuste ilustrativa de 0,10%; sem caixa, compra só o que o caixa paga).

### Os números já medidos

- Estático é aposta convexa: crash −10%/sem ×13 SEM_HEDGE US$ 112.876,79, VENDER US$ 180.000,00, H100_ESTATICO US$ 345.974,42 (o hedge vira a posição); queda lenta −2%/sem ×52 US$ 293.605,49.
- Estático cobra no rebote e no volátil: −50% depois +90% H100_ESTATICO US$ 99.687,39 vs SEM_HEDGE US$ 175.500,00; ano volátil US$ 148.200,46 (prêmio de US$ 31.799,54, 35% do BTC protegido).
- Rebalanceado é o seguro: crash H100_REBAL US$ 181.059,08 ≈ VENDER; rebote US$ 183.250,55. H50_REBAL é parcial (crash US$ 146.967,94, alta lenta US$ 289.104,59) e colhe volatilidade (volátil US$ 181.440,88, acima das réguas).
- Hedge completo rebalanceado exige buffer: H100_REBAL começa sem caixa e não recompra após alta — idêntico ao estático ao centavo em todo caminho que começa subindo (volátil US$ 148.200,46); recomprar ao alvo pede ~US$ 18.000 após +10% e ~US$ 90.000 após +50%, além dos US$ 90.000 do hedge.

### Trade-off

A favor: comprador com motivo estrutural e tamanho, matemática do rebalanceado defensável contra a régua VENDER. Contra: o produto como desenhado entrega o estático (aposta com nome de seguro); o hedge de verdade exige disciplina semanal, buffer e liquidez de ajuste no lote (M4) — um serviço que o desenho não tem. O primeiro rebote vira a manchete se vendido como "proteção".

### Recomendação: não vender o DOWN parado como hedge; se o alvo é o holder, hedge rebalanceado com buffer, `h = 50%` de partida

Decidir junto com o pacote §10 (o lote semanal é o relógio do ajuste) e a T23 (liquidez no tamanho do ajuste).

### O que o responsável pelo projeto precisa decidir (Tese 39)

1. Comprador-alvo: holder que não quer vender, especulador direcional, ou os dois com mensagens separadas?
2. Se hedge: serviço de rebalanceamento + buffer no desenho, ou só documentação de `h` e do prêmio?
3. `h` recomendado 50% ou 100%? Tabela pública estático vs. rebalanceado?
4. Medir demanda desse comprador e capacidade do lote para ajustes (M4) e tendência vs. reversão (M9) antes?

## Tese 40 — Desconto secundário e banda de arbitragem: a saída entre lotes (tese radical, 2026-12-12)

**Fonte:** `teses-radicais/T40_desconto-secundario.md` + `simulation/sim_t40_desconto.py` (stdlib only, self-checks passam). Cenário 53 da simulação principal cruza os números. **Não é decisão tomada.**

### O que é

Questiona sair pelo NAV: no pacote §10 mint/resgate é só no lote semanal, e entre lotes o preço secundário não tem âncora mecânica no NAV. O arbitrador sem hedge carrega a alavancagem derivada `L = (1+r1)/(1−r1)` até o lote, então o desconto de equilíbrio é `r2* ≈ d/L`. Variantes ESPERAR_LOTE, VENDER_1/3/5 (grades sem fonte, M4), VENDER_MM (0,35% ilustrativo com market maker comprometido) e RESGATE_CONTINUO (contrafactual, sem custo de coorte da T37), posição de US$ 90.000 na âncora.

### Os números já medidos

- Assimetria de regime: `r2*` a `d = 5%` é +1,63% após `r1 = +50%` (`L = 3x`), +4,90% na âncora e +14,71% após `r1 = −50%` (`L = 0,333x`); a `d = 3%`: +0,97% / +2,90% / +8,71%. Desconto é seguro barato quando o DOWN perde e caro quando ganha.
- Custo condicional: após −50% e resto plano, esperar US$ 134.865,00 contra vender a 5% US$ 128.250,00 (US$ 6.750,00 sobre o NAV); na âncora plana US$ 89.910,00 contra US$ 85.500,00.
- Esperar é posição: após +50% e mais +10%, esperar US$ 31.468,50 contra vender a 5% US$ 42.750,00; emboscada após +10% zera o esperar contra US$ 76.950,00; reversão completa devolve US$ 89.910,00 a quem esperou e US$ 42.750,00 a quem vendeu a 5%.
- Banda estreita exige desenho: VENDER_MM US$ 134.527,50 após −50%, a US$ 337,50 do resgate contínuo e US$ 6.277,50 acima do vender a 5% — a diferença é quem se compromete a cotar/hedgear, ou o resgate sair do lote (T37).

### Trade-off

A favor de tratar a banda: a promessa de resgate é lida como saída a qualquer hora; desconto de 3–5% no dia da saída vira a manchete. Contra: market maker custa e pode sumir no estresse; resgate contínuo reabre coorte/`L_eff` (T37) e settle fora do lote (M4). Declarar liquidez só semanal é honesto, mas muda o comprador-alvo (T39).

### Recomendação: não prometer liquidez intra-época sem mecanismo — declarar saída só no lote com tabela `r2*`, ou desenhar a banda (MM comprometido ou resgate contínuo com coorte) precificada no M4

Decidir junto com o pacote §10, a T23 e a T37.

### O que o responsável pelo projeto precisa decidir (Tese 40)

1. Liquidez prometida só no lote semanal (com tabela de desconto) ou intra-época também?
2. Se intra-época: market maker comprometido (quem, teto, quem paga) ou resgate contínuo com coorte (T37)?
3. Premium de mint entre lotes na mesma regra ou só o desconto de saída?
4. Medir custo real de hedge/capital do arbitrador e frequência de saída forçada (M4/M9) antes?

## Tese 41 — Cesta multi-ativo: o inverso precisa ser de um ativo só? (tese radical, 2026-12-12)

**Fonte:** `teses-radicais/T41_cesta-multiativo.md` + `simulation/sim_t41_cesta.py` (stdlib only, self-checks passam). Cenário 54 da simulação principal cruza os números. **Não é decisão tomada.**

### O que é

Questiona o subjacente único: cesta 50/50 BTC/ETH de sleeves do pacote §10 diversifica a fronteira terminal (+100% na semana), mas deixa de ser −1x do BTC — é hedge de "cripto cai". Variantes BTC100/ETH100 (réguas), CESTA_ESTATICA (pesos derivam; sempre a média dos sleeves), CESTA_REBAL (50/50 semanal, 0,10% ilustrativo no ajuste) e CESTA_75_25, posição de US$ 90.000, 52 semanas, funding igual nos dois ativos (grade, M8).

### Os números já medidos

- Sincronizado, cesta = BTC puro ao centavo: volátil US$ 58.200,46 e alta +50%×2 US$ 23.477,69 em todas as variantes — sem dessincronia não há diversificação, há rótulo novo.
- Fronteira só no idiossincrático: BTC +100% com ETH +20% zera o BTC100 e deixa a estática em US$ 37.493,67 (75/25: US$ 18.732,77); emboscada BTC +10%/+90% com ETH +5%/+40%: US$ 8.516,51 contra US$ 30.985,98. Se o ETH acompanhar, a cesta morre junto.
- Diluição é o outro lado: crash só BTC US$ 323.097,62 (puro) contra US$ 208.403,30 (estática) e US$ 176.529,98 (rebalanceada vende o vencedor); crash só ETH com BTC plano rende os mesmos US$ 208.403,30 — promessa −1x BTC quebrada nos dois sentidos.
- Rebalancear é aposta de regime: volátil dessincronizado US$ 73.777,70 contra US$ 58.200,46; em tendência perde da estática (crash conjunto US$ 432.539,95 vs US$ 449.308,94).

### Trade-off

A favor: única variante que sobrevive ao salto de +100% sem banda (T26), recap (T33) ou desalavancagem (Tese 7). Contra: muda comprador e promessa (hedge de BTC da T39 vira hedge de cripto com erro de rastreio), correlação em estresse tende a 1 quando a fronteira importa, dois shorts/fundings/oráculos e resgate em BTC que não fecha para o sleeve ETH. Como série separada nomeada, não substitui o DOWN.

### Recomendação: não trocar o DOWN por cesta — no máximo série separada DOWN-CRYPTO comparada à banda (T26) no caminho idiossincrático, após medir correlação extrema no M9

Decidir junto com o pacote §10 e a T26.

### O que o responsável pelo projeto precisa decidir (Tese 41)

1. Série separada DOWN-CRYPTO interessa, ou −1x BTC e ponto (cesta arquivada)?
2. Se série: pesos, estática ou rebalanceada, resgate em quê?
3. Sobreviver ao salto idiossincrático vale metade do payoff no crash só-BTC, contra a banda da T26?
4. Medir correlação BTC/ETH em semanas extremas e funding de ETH (M8/M9) antes?

## Tese 42 — Corrida sob impairment não reconhecido: resgatar a NAV publicado é justo? (tese radical, 2026-12-12)

**Fonte:** `teses-radicais/T42_corrida-impairment.md` + `simulation/sim_t42_corrida.py` (stdlib only, self-checks passam). Cenário 55 da simulação principal cruza os números. **Não é decisão tomada.**

### O que é

Questiona o resgate a NAV publicado quando os ativos sofreram haircut `h` ainda não reconhecido (venue insolvente/pausada, margem presa): quem sai primeiro recebe 100 e a perda concentra em quem fica, `100·(1−h−q)/(1−q)`, zerando em `q = 1−h` — corrida bancária dentro do vault, racional mesmo se `h` é pequeno. Variantes FIFO/PRORATA (lote com marcação antes de precificar)/GATE25/PAUSA de 1 semana, NAV publicado US$ 90.000, 900 DOWN a US$ 100. Difere da T30 (custo de fluxo) e da T40 (desconto secundário).

### Os números já medidos

- Transferência grande com `h` pequeno: `h = 10%`, `q = 25%` deixa quem fica em 86,67 (pro-rata 90); `h = 20%`, `q = 50%` deixa 60 (pro-rata 80); `h = 50%`, `q = 25%` deixa 33,33 (pro-rata 50).
- Limiar `q = 1−h`: `h = 20%`, `q = 80%` zera quem fica sobre ativos que valem 80/token; `q = 90%` paga média de 88,89 a quem sai (últimos a zero).
- Gate limita, não resolve: GATE25 deixa quem fica em 73,33 para qualquer `q ≥ 25%` com `h = 20%`, mas sem reconhecimento só escalona a corrida; recuperação de 50% com `q = 50%`: pro-rata 90, quem fica no FIFO 80.
- Pausa iguala e cobra exposição: 1 semana com BTC +10% entrega 72 a todos, com BTC −10% entrega 88. Mint espelho: mint de 50% do NAV com `h = 20%` faz o novo pagar 100 por token de 86,67 (subsídio de US$ 6.000); mint marcado daria 562,5 tokens contra 450.

### Trade-off

A favor: o lote semanal do pacote §10 já é o mecanismo pro-rata — basta a cláusula de marcar o haircut antes de precificar o lote; com `h = 0` nada muda (controle 100 em tudo) e o incentivo a correr some. Contra: declarar/marcar `h` exige poder discricionário (owner único no MVP; oráculo não vê margem presa), pausa prende quem precisa sair e pode disparar o desconto da T40, gatilho mal calibrado pausa por ruído.

### Recomendação: escrever a regra de impairment no pacote §10 — pausa simétrica de mint/resgate, marcação e reabertura só via lote pro-rata; gate só como teto dentro da regra

Decidir junto com o pacote §10, a Tese 4 e a T30/T40.

### O que o responsável pelo projeto precisa decidir (Tese 42)

1. A regra de impairment entra no pacote §10, ou o resgate a NAV publicado continua sem cláusula de perda?
2. Quem/o que declara o impairment e marca `h`, e qual o prazo máximo de pausa?
3. Gate de 25%/semana como teto adicional, mesmo só atrasando a corrida sem reconhecimento?
4. Na pausa, o short continua ligado (72/88) ou fecha e congela o NAV?

## Tese 43 — Capacidade e teto de mint: o −1x sobrevive ao próprio sucesso? (tese radical, 2026-12-12)

**Fonte:** `teses-radicais/T43_capacidade-teto-mint.md` + `simulation/sim_t43_capacidade.py` (stdlib only, self-checks passam). Cenário 56 da simulação principal cruza os números. **Não é decisão tomada.**

### O que é

Questiona o custo de execução constante em qualquer tamanho: a liquidação semanal do pacote §10 negocia o nocional inteiro (1x o NAV) duas vezes, 104 trades cheios por ano, e impacto cresce com o trade (`A·sqrt(trade/ADV)`, grades `A = 50` bps, `ADV = US$ 2 bi/dia`, sem fonte — M4). Holder de US$ 90.000 em ano plano (carry = funding +5,6%/ano − settle − impacto) em vaults de US$ 90 mil a US$ 900 mi; políticas SEM_TETO/TETO_25M/TETO_10M com demanda de US$ 90 mi; variante DELTA (ajustar só o delta, cf. T20).

### Os números já medidos

- Breakeven de capacidade: arrasto anual de impacto = funding a NAV ≈ US$ 24,5 mi (US$ 98,1 mi com `A = 25`; US$ 6,1 mi com `A = 100` — cai 4x quando `A` dobra). Ano plano do holder: US$ 93.381,09 a NAV de US$ 90 mil, US$ 90.493,94 a US$ 9 mi, US$ 83.910,55 a US$ 90 mi (−6,8% com BTC parado), US$ 66.034,37 a US$ 900 mi.
- Capacidade é sangria de carry, não evento: liquidar pós-crash (−50%) custa US$ 11,09 no vault de referência e US$ 1.109,14 no de US$ 900 mi, uma vez; o que mata é repetir o trade cheio 104x/ano.
- Teto protege incumbente e exclui demanda: com demanda de US$ 90 mi, TETO_25M devolve o holder a US$ 88.411,93 deixando US$ 65 mi fora; TETO_10M, US$ 90.323,23 e US$ 80 mi fora. Sem teto, cada mint novo piora o carry de todos sem pagar (externalidade fora da taxa fixa, cf. T30).
- O desenho da liquidação decide: DELTA corta o arrasto por `r^1,5` ≈ 31,6x a `|r| = 10%` — vault de US$ 90 mi com delta = vault de US$ 90 mil com liquidação cheia no ano plano (US$ 93.381,09); US$ 900 mi com delta fica em US$ 92.679,30.

### Trade-off

A favor: sem teto nem delta há um tamanho máximo implícito acima do qual o carry inverte em silêncio; teto é parâmetro auditável e cria escassez declarada. Contra: teto rejeita crescimento e a fila vira prêmio secundário (T40 com sinal trocado), o nível depende de `A`/ADV não medidos, teto fixo em dólar envelhece; delta exige PnL não realizado (Tese 1).

### Recomendação: não prometer escala ilimitada — teto de mint como parâmetro no pacote §10 ou ajuste só do delta antes de crescer; medir `A`/ADV (M4) antes de fixar o número

Decidir junto com o pacote §10, a T20 e a T30.

### O que o responsável pelo projeto precisa decidir (Tese 43)

1. Teto de mint como parâmetro, ou crescimento livre com degradação de carry declarada?
2. Se teto: fixo em dólar ou fração do ADV/OI medidos? Excedente rejeitado ou em fila?
3. Ajuste só do delta (T20/Tese 1) antes de qualquer escala?
4. Medir `A`/ADV reais no M4 antes de fixar número (breakeven US$ 6,1–98,1 mi conforme a grade)?

## Tese 44 — ADL: a venue fecha o short lucrativo à força no crash? (tese radical, 2026-12-12)

**Fonte:** `teses-radicais/T44_adl-fechamento-forcado.md` + `simulation/sim_t44_adl.py` (stdlib only, self-checks passam). Cenário 57 da simulação principal cruza os números. **Não é decisão tomada.**

### O que é

Questiona o short do pacote §10 sobreviver à semana inteira: em cascata de liquidação dos longs, a venue pode fechar à força posições lucrativas (ADL) — no crash, o vault é o short lucrativo, e o payoff é truncado justamente no evento que o DOWN promete pagar. Vault de US$ 90.000, short de 1 BTC; ADL fecha a fração `f` a `Pa`, perda `= f·(Pa − Pf)`; variantes SEM_ADL/ADL_SEM_REHEDGE/ADL_REHEDGE (reabre a `Pa`, maker 0,015% grade)/DUAS_VENUES (`f/2`, T27)/HAIRCUT20. Grades `f`/`Pa`/`h` sem fonte (M4). Difere da T42 (impairment) e da T27 (venue morta): a venue está viva, só desliga o hedge.

### Os números já medidos

- Crash −50%: ADL 50% a −30% corta US$ 135.000,00 → US$ 126.000,00 (perda US$ 9.000,00, 10% do NAV); ADL 25% deixa US$ 130.500,00; ADL 100% cedo a −10% deixa US$ 99.000,00 (+10% em vez de +50%, perda de 40% do NAV) — o momento domina a fração, e cobrir com fundo de seguro custaria 10–40% do NAV.
- Rehedge imediato restaura o payoff menos US$ 4,73 de taxa (US$ 134.995,27), se executar a `Pa` no meio da cascata; duas venues cortam a perda pela metade (US$ 130.500,00); haircut de 20% do lucro coincide no crash −50% (US$ 126.000,00) e diverge no −75% (US$ 144.000,00 vs ADL US$ 137.250,00).
- Sem rehedge o ADL vira outro produto: crash −50% com rebote a 90k termina em US$ 103.500,00 contra US$ 90.000,00 da régua (lucro travado), e o rehedge desfaz a ajuda (US$ 89.995,27).

### Trade-off

A favor de desenhar a defesa: detecção do nocional + rehedge fora do lote é barato e já exigido pela reconciliação da Tese 4. Contra: rehedge em cascata pode sofrer ADL de novo ou não executar a `Pa`, e concentra exposição na venue estressada; declarar a truncagem sem defesa enfraquece a promessa −1x no crash.

### Recomendação: vigilância do nocional com gatilho de rehedge fora do lote, critério de venue incluindo ADL/fundo de seguro no M4, e truncagem declarada se o rehedge falhar

Decidir junto com o pacote §10, a Tese 4, a T27 e a T35.

### O que o responsável pelo projeto precisa decidir (Tese 44)

1. Keeper autorizado a reabrir o short fora do lote ao detectar encolhimento do nocional, ou só no lote?
2. Regra de ADL/fundo de seguro da venue entra como critério de escolha (M4)?
3. Dividir entre venues (T27) também como defesa de ADL, sabendo que só corta a perda pela metade?
4. Declarar a truncagem como risco, ou fundo de seguro cobre até um teto (10–40% do NAV nos casos)?

## Tese 45 — Colateral misto: α em wBTC, (1−α) em USDC? (tese radical, 2026-12-12)

**Fonte:** `teses-radicais/T45_colateral-misto.md` + `simulation/sim_t45_colateral_misto.py` (stdlib only, self-checks passam). Cenário 58 da simulação principal cruza os números. **Não é decisão tomada.**

### O que é

Questiona o colateral ser um ativo só: o desenho atual é α=1 (wBTC, short 2x, fronteira ~+50%) e o pacote §10 é α=0 (USDC, short 1x, fronteira ~+100%) — extremos de um dial nunca quantificado no meio (o adendo dos cenários 25–26 registrou a diversificação como tese nova). Colateral α BTC em wBTC + (1−α)·US$ 90.000 em USDC, short `L = 1 + α`; payoff bruto idêntico para todo α (`NAV = 180.000 − P`, identidade). O α muda só fronteira `1/L`, qual despeg morde (USDC −13% cenário 25 sobre 1−α; desconto wBTC −10% grade M4 sobre α), carry sobre `L` e swap/giro.

### Os números já medidos

- Crash −50% paga US$ 135.000,00 em todo α; α=0,5 (fronteira +66,67%) sobrevive à alta de +60% com US$ 36.000,00 onde α=1 morre, e α=0,25 (fronteira +80%) sobrevive a +70% com US$ 27.000,00.
- Minimax de despeg isolado em α* = 13/23 = 0,5652: pior despeg US$ 84.913,04 (−5,65% do NAV) contra −13%/−10% nos extremos — mas fronteira de só +63,89% (morre no +70%). Nenhum α vence fronteira e minimax ao mesmo tempo.
- Com os dois despegs juntos a diversificação não ajuda (perda interpola 13%→10%; melhor α=1, US$ 81.000,00); funding grade −10 bps/dia escala com `L` (US$ 630,00/945,00/1.260,00 por semana a α=0/0,5/1) e o α alto troca swap de saída (US$ 900,00 a α=1 vs US$ 1.350,00 a α=0, a 100 bps grade) por giro de reâncora (`α·US$ 90.000`).

### Trade-off

A favor: a decisão pacote-vs-atual vira dial com preço explícito, sem tocar a promessa −1x; α≈0,25–0,5 mantém lastro parcial em BTC com fronteira de +67–80%. Contra: duas contabilidades e dois despegs para vigiar, identidade "lastreado em BTC" vira fração, e o minimax depende das grades 13%/10%.

### Recomendação: decidir o pacote §10 como escolha de α (0 / 0,25 / 0,5 / 1), não como sim/não

Fronteira manda → α≤0,25; despeg isolado manda → α≈0,57. Medir desconto wBTC/BTC em estresse e margem cross do wBTC no M4 antes de fixar α. Decidir junto com o pacote §10 e a Tese 7.

### O que o responsável pelo projeto precisa decidir (Tese 45)

1. Colateral como dial α ou escolha binária (pacote α=0 vs atual α=1)?
2. Se dial: α pela fronteira (≤0,25) ou pelo minimax de despeg (≈0,57)?
3. Lastro parcial em BTC sustenta a identidade, ou ela exige α=1?
4. Medir desconto wBTC e margem cross no M4 antes de fixar α?

## Tese 46 — Tranche júnior de primeira perda (tese radical, 2026-12-12)

**Fonte:** `teses-radicais/T46_tranche-junior.md` + `simulation/sim_t46_tranche_junior.py` (stdlib only, self-checks passam). Cenário 59 da simulação principal cruza os números. **Não é decisão tomada.**

### O que é

Questiona o NAV do holder ser a única margem: capital externo júnior `J = b·S` dentro da margem absorve a primeira perda semanal, ganho inteiro do sênior, short com nocional `S`, prêmio grade sobre `J` (10%/50% ao ano, sem fonte, M4). Fronteira sênior `1+b`. Difere da T25 (reserva interna), da T33 (standby no gatilho) e da T23 (tranches de tempo); na prática o júnior vende um put spread semanal (T15). Júnior do próprio holder = desalavancagem (Tese 7), não tese.

### Os números já medidos

- Sem reposição (b=0,25): salto +100% deixa US$ 23.453,32 vs zero (fronteira +125%), emboscada US$ 23.502,64 vs US$ 8.516,51, volátil US$ 74.561,27 vs US$ 58.200,46; custo no plano prêmio de US$ 2.363,96/ano (sênior US$ 91.298,38 vs US$ 93.708,98). Júnior perde os US$ 22.500,00 em quase todo caminho adverso — payoff binário de opção.
- Com reposição a prêmio fixo é arbitragem contra o júnior: absorve US$ 859.815,87 no ano volátil (líquido −US$ 851.547,18, sênior US$ 876.741,22) e US$ 94.310,36 na alta lenta; nem prêmio de 50%/ano sobre `J` fecha (júnior −US$ 768.870,05 no volátil, plano do sênior US$ 78.934,73). Reposição só com reprecificação semanal = T15.
- Júnior50 sobrevive ao +125% com US$ 22.232,13 (fronteira +150%), ao dobro do prêmio no plano (US$ 88.887,79).

### Trade-off

A favor (sem reposição): fronteira +125% sem mudar exposição nem colateral, proteção no evento que zera o pacote. Contra: provedor inexistente, prêmio justo é preço de opção (a grade de 10% provavelmente subprecifica), participação no ganho pode ser o preço, substância jurídica de tranche/seguro não modelada.

### Recomendação: arquivar reposição a prêmio fixo; sem reposição só com cotação real junto da T15

Cotar tranche sem reposição e put spread da T15 juntos no M4 e ficar com o mais barato, se algum. Decidir junto com o pacote §10, a T15, a T25 e a T33 — quatro jeitos de pagar por proteção, só um precisa existir.

### O que o responsável pelo projeto precisa decidir (Tese 46)

1. Proteção de primeira perda interessa, ou a fronteira do pacote §10 basta?
2. Se interessa: sem reposição cotado junto da T15 no M4, ou arquivar até existir provedor?
3. Reposição a prêmio fixo arquivada, restando só reprecificação semanal (T15)?
4. Júnior com participação no ganho é aceitável se for o preço do provedor?

## Tese 47 — Basis mark/index: o NAV é marcado em qual preço? (tese radical, 2026-12-12)

**Fonte:** `teses-radicais/T47_basis-mark-index.md` + `simulation/sim_t47_basis_mark.py` (stdlib only, self-checks passam). Cenário 60 da simulação principal cruza os números. **Não é decisão tomada.**

### O que é

Quantifica a lacuna do M5 (pergunta 4 da Tese 1: a reconciliação mark vs. spot do oráculo "não tem número"; a T34 deixou o basis fora do modelo). No pacote §10 o PnL/liquidação são marcados no mark da venue e mint/resgate no index do oráculo; basis `b = mark/index − 1`, retorno semanal do mark `(1+r)·(1+b1)/(1+b0) − 1`. Variantes: pacote (`b = 0`), basis fixo +2%, beta+10 (`b1 = +0,10·r`), beta−10 e alargamento único de 2pp — grades sem fonte (M4/M9).

### Os números já medidos

- O nível não importa, a variação importa: basis fixo de +2% reproduz o pacote ao centavo em todos os caminhos; alargamento único de 2pp custa US$ 1.872,17 no plano (US$ 91.836,81 vs US$ 93.708,98), uma vez.
- A fronteira é no mark: beta+10 derruba a fronteira no index de +100% para +84,43% — salto de +85% deixa US$ 14.142,06 no pacote e zero no beta+10; emboscada (+10%/+90%) e rebote (−50%/+90%) também zeram onde o pacote sobrevive com US$ 8.516,51/US$ 14.187,39. Beta−10 sobe a fronteira para +129,84% e o salto de +100% sobrevive com US$ 16.733,33.
- Gap oráculo/venue (a opção gratuita do M5): semana de +50% com beta+10 publica NAV de US$ 45.000 com equity de US$ 38.250 na venue — gap de US$ 6.750,00 (7,5% do NAV). Ganho de basis no crash é empréstimo: beta+10 termina o crash em US$ 322.451,82, abaixo do pacote (US$ 323.097,62), após a normalização.

### Trade-off

A favor de tratar: lacuna registrada do próprio desenho; correção declarativa barata (fronteira "no mark da venue", NAV de mint/resgate pela equity da venue ou pausa por tolerância de `|Δb|`). Contra: marcar pelo mark importa o ruído da venue para o preço do DOWN (T34 ao contrário); pausa por `Δb` quebra a liquidez no estresse (T40); o beta real pode ser ~0 em venue profunda — só a medição decide.

### Recomendação: não publicar fronteira/NAV sem o qualificador do mark; medir Δb/beta no M4/M9

Medir a série semanal de `Δb` e o beta mark/index na venue candidata (junto da série real do M9) antes de fixar tolerância; se o beta for materialmente positivo, a fronteira honesta é a do mark. Decidir junto com o pacote §10, a Tese 1 (pergunta 4), a T34 e a T42.

### O que o responsável pelo projeto precisa decidir (Tese 47)

1. NAV de mint/resgate pela equity/mark da venue, ou pelo oráculo com pausa acima de tolerância de `|Δb|` — qual?
2. Fronteira publicada como "no mark da venue" (número do M4), ou +100% do oráculo como manchete com ressalva?
3. Medir `Δb`/beta entra no M4/M9, ou a grade beta±10 basta como estresse?
4. Beta positivo e grande: reduzir o short (Tese 7) ou aceitar a fronteira do mark?

## Tese 48 — Prova do hedge: o NAV pressupõe um short que ninguém conferiu? (tese radical, 2026-12-12)

**Fonte:** `teses-radicais/T48_prova-do-hedge.md` + `simulation/sim_t48_prova_hedge.py` (stdlib only, self-checks passam). Cenário 61 da simulação principal cruza os números. **Não é decisão tomada.**

### O que é

Precifica o short simplesmente não estar lá (não montado, metade, fechado e não reaberto, desviado) e ninguém perceber por `L` semanas: NAV publicado evolui como o pacote íntegro, equity real com fração `h` do short-alvo; a prova/atestação após `L` semanas reancora o publicado no real. Venue com posição legível na cadeia ≈ `L` 0; atestação semanal `L = 1`; mensal `L = 4`; sem prova, nunca. Grades sem fonte (M4).

### Os números já medidos

- Até com BTC parado o gap nasce: sem hedge, o publicado credita funding nunca recebido — gap de US$ 3.708,98 em 52 semanas no plano (4,12% do NAV inicial); prova semanal limita a US$ 69,92/janela, mensal a US$ 280,02.
- No crash, lastro real de 27,86¢ por dólar publicado: publicado US$ 323.097,62 sobre US$ 90.000,00 reais (gap US$ 233.097,62); os primeiros 27,86% do supply resgatando pelo publicado drenam tudo. Meio hedge: gap de US$ 115.788,79 (35,8% do publicado).
- Prazo de detecção é parâmetro de risco: no crash, detectar em 1 semana termina em US$ 293.525,80, em 4 semanas em US$ 220.081,66 — a diferença prova semanal vs mensal vale US$ 73.444,14 (81,6% do NAV inicial).
- Incentivo assimétrico: sem hedge a equity real é caixa (US$ 90.000,00 em todo caminho) e bate o publicado no volátil (US$ 58.200,46) e na alta — pular o hedge ganha no lateral/alta, o detentor paga a cauda do crash. Salto de +100%: morte publicada (0) com US$ 90.000,00 reais em caixa; a prova ressuscita (US$ 93.636,23), sem prova o resíduo não tem dono definido.

### Trade-off

A favor de tratar: é o risco que cresce sem sinal de mercado; correção declarativa (prazo máximo de prova + pausa por prova vencida + regra do resíduo). Contra: venue legível na cadeia pode custar liquidez (critério novo de venue no M4, junto da T44); atestação é foto marcada (window dressing) e custa; pausar por prova vencida quebra liquidez num atraso burocrático (T40); probabilidade do evento não medida — grade do prazo, não previsão.

### Recomendação: declarar `L` máximo e a regra do resíduo no pacote §10; medir legibilidade da posição no M4

Prova de reservas do colateral não basta — provar posição (nocional, margem, PnL) contra passivos (supply), com frescura. Pausar mint com prova vencida; teto de mint atrelado à equity atestada (T43). Decidir junto com o pacote §10, a Tese 4, a T42 e a T43.

### O que o responsável pelo projeto precisa decidir (Tese 48)

1. `L` máximo aceitável: contínuo (venue legível na cadeia), 1 semana, 4 semanas ou sem prova?
2. Legibilidade da posição vira critério de venue no M4, mesmo custando liquidez?
3. Prova vencida pausa mint? Também resgate (T42)?
4. Resíduo/excedente (gap negativo, morte publicada com caixa vivo) é do detentor, com regra de ressurreição escrita?

## Tese 49 — Oráculo parado (preço velho): a pausa por divergência pega os dois feeds congelados juntos? (tese radical, 2026-12-12)

**Fonte:** `teses-radicais/T49_oraculo-parado.md` + `simulation/sim_t49_oraculo_parado.py` (stdlib only, self-checks passam). Cenário 62 da simulação principal cruza os números. **Não é decisão tomada.**

### O que é

Precifica mint/resgate a preço velho quando os dois feeds congelam juntos: divergência zero, pausa de 1% nunca dispara, BTC real andou `r` desde o print. NAV publicado US$ 90.000,00 a US$ 100,00 velho; equity verdadeira `90.000·(1−r)`; fluxo `f = 10%`. Lucro do ator: mint `−90.000·f·r/(1+f)`, resgate `90.000·f·r` (sem denominador, drena se `f ≥ 1−r`). Difere da T34 (âncora do lote), T47 (mark/index) e T42 (impairment). Grades sem fonte (M4/M9).

### Os números já medidos

- Gatilho cego ao congelamento comum: com um feed vivo, a pausa de 1% limita a extração a US$ 90,00/US$ 81,82 por episódio; com ambos congelados, a coluna é idêntica à de sem pausa — US$ 1.800,00 no episódio de +20% real, US$ 4.500,00 no de +50% (f = 10%).
- Pausar só mint deixa o vazamento maior aberto: resgate velho vaza mais no mesmo |r| (US$ 1.800,00 vs US$ 1.636,36 a 20%) e drena — a +90% real, resgatar 10% do supply pelo preço velho leva os US$ 9.000,00 inteiros da equity verdadeira e quem fica fica com US$ 0,00; a +50% com f = 50%, extração de US$ 22.500,00.
- Opção gratuita: o ator só exerce o lado lucrativo, média dos episódios de ±5% é US$ 429,55 por episódio a f = 10% (0,48% do NAV); a taxa de fluxo de 0,1% cobre US$ 9,00 (US$ 450,00 → US$ 441,00 no +5%). Taxa não substitui frescura.

### Trade-off

A favor de tratar: vazamento sem venue/keeper/hedge falhando — só o relógio do feed — e correção declarativa (idade máxima do print + pausa ou fila). Contra: pausar resgate por print velho prende quem precisa sair no estresse (T40/T42), pausa falsa em mercado parado, frequência de congelamento comum não medida — grade por episódio, não previsão. Se o lote já confere print fresco no instante de precificar, a janela é a do lote — verificar onde o fluxo lê preço antes de pagar pela defesa.

### Recomendação: declarar frescura (idade máxima do print) ao lado da divergência; medir heartbeat/fonte comum no M4

Print vencido pausa total, só resgate (o lado que drena) ou fila até o próximo print. Decidir junto com o pacote §10, a Tese 4, a T34, a T40 e a T42.

### O que o responsável pelo projeto precisa decidir (Tese 49)

1. Idade máxima do print vira parâmetro declarado, ao lado da divergência de 1%? Qual teto?
2. Print vencido pausa mint e resgate, só resgate, ou fila até o próximo print?
3. Pausa falsa em mercado parado é aceitável, ou idade só combinada com movimento/divergência?
4. Medir heartbeat/idade e fonte comum dos feeds no M4 antes de fixar o teto?

## Tese 50 — Ponte e margem presa: onde mora o colateral entre a chain do vault e a venue? (tese radical, 2026-12-12)

**Fonte:** `teses-radicais/T50_ponte-margem-presa.md` + `simulation/sim_t50_ponte_margem.py` (stdlib only, self-checks passam). Cenário 63 da simulação principal cruza os números. **Não é decisão tomada.**

### O que é

Precifica o M7 (ponte + custódia da margem se a venue for outra chain, custo fora do −1,55%/ano): a margem pode estar em trânsito (mint depositado ainda sem hedge), presa (ponte parada, resgate na fila) ou perdida. Defesa candidata: buffer local `b` que nunca atravessa. Short nocional = NAV, margem `(1−b)·NAV`; payoff idêntico para todo `b` enquanto o short vive, fronteira da margem em `1−b`. Difere da T27, T42, T44 e T48. Grades sem fonte (M4/M7).

### Os números já medidos

- Buffer não é arrasto, é troca de fronteira por piso: plano (US$ 93.708,98), volátil (US$ 58.200,46) e crash (US$ 323.097,62) idênticos ao centavo para todo `b`; o preço é a fronteira (+100% a `b = 0`, +80% a `b = 0,2`, +50% a `b = 0,5`, manutenção ignorada).
- O piso só existe sem recurso: salto de +100% deixa US$ 18.727,25 (`b = 0,2`) e US$ 46.818,11 (`b = 0,5`) onde o pacote zera; emboscada US$ 16.856,54 vs US$ 8.516,51 do pacote — a perda além da margem ficou com a venue (seguro/ADL, T44). Com recurso, toda coluna buffer colapsa no pacote. Buffer pequeno pode ser o pior dos dois: `b = 0,1` termina a emboscada abaixo do pacote (US$ 8.428,27 vs US$ 8.516,51).
- Episódio que não depende de recurso: ponte parada com resgate de 50% — `b = 0,2` paga US$ 18.000,00 agora e enfileira US$ 27.000,00; `b = 0` paga zero agora. Perda total da margem deixa o buffer (US$ 18.000,00 / US$ 45.000,00). Mint em trânsito (10% do NAV, BTC −20% atravessando): gap de −US$ 1.800,00 contra o prometido.

### Trade-off

A favor de tratar: o M7 já obriga desenhar ponte + custódia + fallback antes da Fase 2; a tese dá o parâmetro (`b`) e os episódios, sem custo nos caminhos normais. Contra: com recurso (provável até prova em contrário) o piso some e `b` alto só antecipa a morte do hedge; venue na mesma chain apaga a ponte — `b` é prêmio de uma escolha de venue. Frequência de ponte parada não medida.

### Recomendação: não fixar `b` antes de medir recurso/manutenção/latência da ponte no M4/M7

Se sem recurso for real e documentado, `b` vira dial de promessa (fronteira vs piso, junto da Tese 7); se houver recurso, `b` pequeno só como liquidez de fila ou zero com fila declarada. Decidir junto com o pacote §10, a Tese 4 (venue), a T27, a T40 e a T42.

### O que o responsável pelo projeto precisa decidir (Tese 50)

1. Buffer local `b` entra como parâmetro do desenho de ponte (M7)? Liquidez de fila (~10–20%) ou piso declarado (50%, fronteira +50%)?
2. Piso sem recurso é promessa vendável ("−1x até 1−b, piso b") ou só defesa interna?
3. Mint precifica só com margem pousada, ou no depósito com gap declarado?
4. Medir recurso/manutenção/latência no M4/M7 antes de fixar `b`?

## Tese 51 — A fronteira se move: margem de manutenção (tese radical, 2026-12-12)

**Fonte:** `teses-radicais/T51_margem-de-manutencao.md` + `simulation/sim_t51_margem_manutencao.py` (stdlib only, self-checks passam). Cenário 64 da simulação principal cruza os números. **Não é decisão tomada.**

### O que é

A fronteira publicada do pacote (+100%/semana) assume margem de manutenção `mm = 0`. Venue real liquida quando `equity/nocional_mark < mm`, ou seja em `r* = (1−mm)/(1+mm)`: `mm = 1%` → +98,02% (o número solto da T32), 5% → +90,48%, 10% → +81,82%, 25% → +60,00%. A tese precifica a escada, o resíduo, o pico intra-semana e a fronteira andando sem o preço andar (hike de `mm` em estresse, tier por tamanho pós-crash). Difere da T44 (ADL), da T50 (buffer/ponte) e da Tese 7 (desalavancar por escolha). Grades sem fonte (M4).

### Os números já medidos

- `mm` não é arrasto, é fronteira: plano (US$ 93.708,98), volátil (US$ 58.200,46), crash (US$ 323.097,62) e alta +50%×2 idênticos ao centavo para todo `mm`.
- Liquidar no limite trunca em vez de zerar: salto de +100% deixa US$ 17.024,77 (`mm10`) e US$ 37.454,49 (`mm25`) onde o pacote zera — mas `mm10` executado em gap zera igual e termina a emboscada abaixo do pacote (US$ 8.428,27 vs US$ 8.516,51). O piso é execução, não regra.
- A liquidação olha o pico intra-semana, não o fechamento: +60%/−50% na mesma semana fecha −20% (pacote US$ 112.430,60), mas `mm25` liquida no pico e termina em US$ 37.454,49; +90%/−50% fecha −5% (pacote US$ 98.389,38), `mm5` sobrevive por 0,48 ponto, `mm10` termina em US$ 17.024,77. Reversão entre semanas quase não pune (`mm25` US$ 56.161,58 vs US$ 56.295,94) — o dano é pico sem rehedge e gap/taxa.
- Fronteira andando sozinha: a +60% a razão equity/nocional é 25,00% (equity US$ 36.000,00, nocional US$ 144.000,00); hike de `mm` para 30% (grade) liquida sem o preço andar, taxa grade de 1% do nocional = US$ 1.440,00. Tier pós-crash (`mm` 1%→10%, grade) corta a fronteira da semana seguinte de +98,02% para +81,82% — crescer compra fronteira menor.

### Trade-off

A favor de tratar: +100% é o número mais citado do pacote e hoje é teto com `mm = 0`; `r* = (1−mm)/(1+mm)` transforma a promessa em função do parâmetro que a venue controla. Contra: se o `mm` real for ~1%, o efeito (+98,02%) é ruído; a tese só morde com `mm` grande, hike ou tiers — nada medido (M4). E liquidar cedo protege nos saltos: "`mm` alto é ruim" é falso sem qualificar pico vs fechamento e gap vs limite.

### Recomendação: publicar a fronteira como função do `mm` e medir a tabela da venue no M4

Critério de venue junto da T44/T48: definição de `mm`, tiers por tamanho, política de hike, taxa de liquidação, liquidação parcial. Se o `mm` efetivo passar de ~5%, escolher entre rotular a fronteira menor (<+90%), postar margem extra (T50) ou reduzir o short (Tese 7). Decidir junto com o pacote §10, a Tese 7, a T32, a T43, a T44 e a T50.

### O que o responsável pelo projeto precisa decidir (Tese 51)

1. Fronteira publicada vira função do `mm` da venue, ou +100% fica como teto rotulado "mm=0"?
2. Tabela de `mm`/tiers/hike/taxa entra como critério de venue no M4?
3. `mm` efetivo >5%: rotular fronteira menor, margem extra, ou short menor (Tese 7)?
4. Resíduo de liquidação rehedgeia fora do lote (keeper) ou só no lote?

## Tese 52 — Transferência direta ao vault: doação, engano e o ataque que não paga (tese radical, 2026-12-12)

**Fonte:** `teses-radicais/T52_doacao-direta.md` + `simulation/sim_t52_doacao_direta.py` (stdlib only, self-checks passam). Cenário 65 da simulação principal cruza os números. **Não é decisão tomada.**

### O que é

O que uma transferência ERC-20 comum de wBTC ao endereço do vault (sem `deposit()`) faz — o ataque de inflação do primeiro depositante e o engano do usuário. Com o short aberto o NAV não é por saldo (`storedNavUsd · (2·P0 − P)/P0`); o saldo só entra no NAV com short fechado ou no sweep do resgate total para o seguro. Não há função de resgate no contrato. A contabilidade modelada é a do contrato, não grade.

### Os números já medidos

- Ataque não paga, por dois motivos: short aberto, doar 10 BTC após depositar 0,001 não move o preço (US$ 100,10), a vítima minta normal (898,2009 DOWN) e o atacante perde os 10 BTC para o seguro no sweep (10,0010 BTC); mesmo no contrafactual por saldo (preço US$ 1.001.101,10), o DOWN de 18 decimais mata o arredondamento — atacante −0,0091 BTC, vítima captura 1,0081 BTC pro-rata. Sensibilidade 0,1–100 BTC: preço e mint idênticos. A contabilidade muda quem captura a doação, não se o ataque paga.
- O risco real é o engano: transferência direta de 1 BTC em operação normal minta 0, não move o preço e só aparece como 1,0010 BTC de seguro no resgate total; volta só discricionária (`withdrawInsurance` do owner após o sweep — antes dele, a contabilidade do seguro nem inclui a doação).
- Estado decide o destino: pós-`emergencyClose` o NAV vira por saldo e 1 BTC doado dobra o preço (US$ 100,10 → US$ 200,20) para os incumbentes; o próximo depósito minta 449,1005 em vez de 899,1000 DOWN.
- Doação não ressuscita nem protege holder: vault terminal continua NAV zero (depósito `NavZero`, resgate reverte) e o valor só vira contabilidade de seguro após o `_settle`; salto +150% zera holders com ou sem doação — o 1 BTC cobre o shortfall de 0,2 BTC da venue/seguro e sobram 0,8000 BTC.

### Trade-off

A favor de tratar: é o erro de usuário mais provável de um vault ERC-20 e hoje o destino do valor é invisível e dependente do estado. Contra código novo: função de resgate é poder novo do owner (superfície de saque arbitrário se mal limitada); documentar + sweep visível resolve a maior parte sem poder novo.

### Recomendação: documentar "transferência direta = doação ao seguro" e varrer o excesso com evento

Whitepaper/README/interface declaram o destino; sweep periódico do excesso de saldo sobre NAV+seguro para o seguro, com evento, para a doação ficar visível e devolvível sem esperar o resgate total. Resgate ao remetente só com demanda real, limitado ao excesso e com timelock. Decidir junto com o pacote §10 e a T42.

### O que o responsável pelo projeto precisa decidir (Tese 52)

1. Transferência direta declarada como doação ao seguro (documentação/interface), ou resgate ao remetente comprovado?
2. Sweep periódico do excesso com evento entra no desenho, ou só o sweep do resgate total?
3. Se houver resgate: limite ao excesso, timelock e prova do remetente como?
4. Depósito logo após `emergencyClose`+`unpause` a preço por saldo (inflável por saldo avulso) é aceitável, ou exige re-âncora antes de mint?

## Tese 53 — Custo fixo por lote (gás + keeper): o NAV mínimo viável (tese radical, 2026-12-12)

**Fonte:** `teses-radicais/T53_custo-fixo-keeper.md` + `simulation/sim_t53_custo_fixo_keeper.py` (stdlib only, self-checks passam). Cenário 66 da simulação principal cruza os números. **Não é decisão tomada.**

### O que é

Todo custo precificado no repo é proporcional ao NAV/nocional; o custo fixo de um lote de liquidação (gás + mínimo do keeper) está registrado como "não modelado" e nunca ganhou número (ressalvas da T23, T26 e T35). `drag = lotes/ano · F / NAV`, com grades de `F` sem fonte (US$ 0,50/5/50/500 por lote — medir é M4), frequências mensal/semanal/diária/tranches×7 e BTC parado isolando o fixo.

### Os números já medidos

- Na escala do modelo (NAV US$ 90 mil), o pacote semanal a F=50 adiciona 2,8889%/ano de fixo (US$ 2.600/ano) — quase o triplo do custo proporcional do pacote (−1,55%/ano); a F=5 adiciona 0,2889%/ano, a F=0,50 some (0,0289%/ano). NAV mínimo p/ drag ≤0,10%/ano: US$ 260 mil a F=5 semanal, US$ 2,6 mi a F=50.
- Frequência multiplica o fixo: diário a F=5 custa 2,0278%/ano por cima dos −48% a −67%/ano proporcionais (F=50: 20,2778%/ano); tranches da T23 (364 lotes/ano) pagam 1,73 pp/ano a mais que o lote semanal único a F=5 — preço que a T23 não mostrava. Mensal a F=50: 0,6667%/ano.
- Keeper é liveness (T35): recompensa de 0,1% do NAV/lote vale US$ 90 a NAV US$ 90 mil — cobre F=50, não F=500; NAV mínimo p/ recompensa cobrir F é `1000·F` (US$ 500 mil a F=500).
- Espiral: BTC parado, F=500 semanal zera o NAV de US$ 90 mil em 3,46 anos só de fixo, com drag percentual acelerando. Usuário: gás ida e volta iguala as taxas mint/resgate num ticket de `1000·F` (US$ 5.000 a F=5); ticket de US$ 100 a F=5 paga 10% de gás.

### Trade-off

A favor de declarar: NAV mínimo de lançamento como função de F + chain escolhida pelo F medido tornam visível o único custo que pune escala pequena. Contra: F é grade sem fonte — gás e mercado de keeper mudam, e NAV mínimo publicado com F errado vira promessa errada nos dois sentidos.

### Recomendação: medir F no M4 e declarar NAV mínimo como função de F

Antes de publicar qualquer custo do pacote, medir gás real do lote na chain candidata e cotação de keeper; declarar NAV mínimo `lotes·F/0,1%` (não número solto) e gatilho de desligamento ordenado abaixo dele; recompensa do keeper fixa vs percentual com piso junto com a T35; batching de mint/resgate junto com a T23/T30. Decidir junto com o pacote §10, a T17, a T23, a T35 e a T43.

### O que o responsável pelo projeto precisa decidir (Tese 53)

1. NAV mínimo de lançamento declarado como função de F medido, ou lançamento em qualquer escala aceitando o drag?
2. Chain escolhida pelo F do lote (custo fixo) entra como critério da Fase 2, ao lado de venue/liquidez?
3. Recompensa do keeper: fixa em dólar, percentual do NAV, ou percentual com piso em dólar?
4. Abaixo do NAV mínimo: desligamento ordenado (fechar short, devolver pro-rata) ou continuar operando com drag crescente?

## Tese 54 — Depeg do colateral × movimento do BTC: amplificação e corrida que troca de sinal (tese radical, 2026-12-12)

**Fonte:** `teses-radicais/T54_depeg-colateral.md` + `simulation/sim_t54_depeg_colateral.py` (stdlib only, self-checks passam). Cenário 67 da simulação principal cruza os números. **Não é decisão tomada.**

### O que é

`docs/RISKS.md` §6 registra que o wBTC pode descolar do BTC e a T45 precificou 10% de desconto com BTC parado; a interação nunca ganhou número. Short sobre BTC real, colateral embrulhado, NAV publicado pelo oráculo BTC/USD — que não enxerga a razão wBTC/BTC (divergência zero, a pausa de >1% nunca dispara). Balanço na âncora: `equity_real = NAV_pub − d·P`, com grades de `d` (1/5/10/25%) sem fonte no repo.

### Os números já medidos

- Shortfall `d·P` encolhe no crash e cresce na alta: os mesmos 10% valem 3,33% do NAV publicado após −50% (real US$ 130.500) e 30,00% após +50% (real US$ 31.500) — fator 9 sem o depeg mudar. A +90%, NAV publicado de US$ 9.000 sobre equity real de −US$ 8.100. Fronteira de morte `2/(1+d)−1`: +81,82% (d=10%), +90,48% (d=5%), +60,00% (d=25%) — mesma forma da T51, causa diferente; as duas se compõem.
- Corrida troca de sinal: resgate pago em unidades de wBTC extrai `f·d·(P−NAV_pub)` — fluxo de 10% a d=10% extrai +US$ 900 na alta de +50%, US$ 0 com BTC parado, −US$ 900 no crash (quem sai subsidia quem fica). Incentivo de corrida só no estado fraco, ao contrário da T42/T49.
- Mint com wBTC barato e venda do DOWN ao preço publicado extrai US$ 891 líquidos da taxa num fluxo de 10% do NAV (US$ 81 com limiar de pausa de mint a d=1%); resgatar na hora não extrai nada. Fundo de seguro em wBTC encolhe junto com o colateral.
- Pacote §10 (USDC, short 1x) perde `d·US$ 90.000` fixo em dólar: pior que wBTC no crash (US$ 9.000 vs US$ 4.500), melhor na alta (US$ 9.000 vs US$ 13.500), fronteira +90,00%. O α da T45 é escolha de em qual estado o impairment morde — com BTC parado os perfis são idênticos.

### Trade-off

A favor de tratar: é o único impairment que o oráculo atual não vê nem em princípio. Contra: feed de base wBTC/BTC é dependência nova de oráculo (modos de falha da T49) e `d` é grade sem fonte — correlação depeg×estresse não modelada.

### Recomendação: medir a base wBTC/BTC no M4/M9; pausa, se houver, só de mint por base

Série histórica da base (desvio máximo, duração, correlação com o BTC) antes de qualquer limiar; fronteira de morte declarada como função de `d` (e do `mm` da T51), não o +100% pelado. Decidir junto com o pacote §10, a T40, a T42, a T45 e a T51.

### O que o responsável pelo projeto precisa decidir (Tese 54)

1. Pausa de mint por base wBTC/BTC (limiar espelhando o 1% da divergência), ou nenhuma pausa nova?
2. Fronteira de morte publicada como função de `d` e `mm`, ou o +100% com ressalva?
3. Fundo de seguro em wBTC (mesmo depeg do colateral) ou em ativo diferente do colateral?
4. Na escolha de α (T45): impairment de depeg mordendo mais no crash (USDC) ou na alta (wBTC)?

## Tese 55 — Congelamento pelo emissor do colateral: o freeze migra para o lastro (tese radical, 2026-12-12)

**Fonte:** `teses-radicais/T55_congelamento-emissor.md` + `simulation/sim_t55_congelamento_emissor.py` (stdlib only, self-checks passam). Cenário 68 da simulação principal cruza os números. **Não é decisão tomada.**

### O que é

A tabela do README dizia que ninguém pode congelar o DOWN — verdade do token, mas o lastro é ativo emitido (wBTC hoje, USDC no pacote §10). Se o emissor congelar o endereço do vault, o DOWN continua transferível e o resgate paga zero: o congelamento migra do token para o lastro. `φ` = fração congelada do saldo (endereço único é φ=100%; φ=50/25/10% é saldo dividido em 2/4/10 endereços com um congelado), `ρ` = recuperação eventual. Grades sem fonte; quais ativos expõem poder de congelamento é verificação do M4.

### Os números já medidos

- φ=100%: NAV publicado US$ 90.000, líquido US$ 0 — e com BTC −50% o publicado sobe para US$ 135.000 com líquido ainda US$ 0: o ganho fica tão preso quanto o principal. A ρ=100% é só atraso, mas a liquidez é zero igual.
- Corrida de resgate ao preço publicado pago do líquido: extração `(1−φ)·φ·(1−ρ)·NAV` — US$ 22.500 (φ=50%), US$ 16.875 (25%), US$ 8.100 (10%) a ρ=0, e quem fica termina a US$ 0,00 em qualquer φ. Dividir endereços corta a extração, não protege o último holder, e só vale se o congelamento for não-correlacionado.
- ρ=100% zera a extração de valor mas não a corrida: primeiros levam a liquidez, quem fica leva o atraso. ρ=50% a φ=50%: extração US$ 11.250, quem fica a US$ 50,00.
- Mint aberto durante o congelamento subsidia incumbentes: US$ 9.000 líquidos a φ=50%, ρ=0 compram 90 DOWN valendo US$ 4.909,09 (transferência de US$ 4.090,91) e ainda financiam a saída de quem corre. Pausa total e resgate pro-rata in-kind zeram a extração (quem fica a US$ 50,00).
- Pacote §10 troca de emissor, não escapa: o α da T45 vira teto de φ por emissor. Seguro no mesmo endereço/token congela junto. Linha do README qualificada nesta rodada (EN e PT).

### Trade-off

A favor de tratar: quebra a promessa "resgate sempre em BTC" sem nenhum número do desenho se mover; defesa declarativa é barata. Contra: φ/ρ sem fonte, poder de congelamento varia por ativo e não foi verificado, dividir saldo multiplica keeper/reconciliação (T27) contra evento correlacionado que a divisão não resolve.

### Recomendação: verificar o poder de congelamento por ativo no M4; declarar a regra de resgate sob congelamento junto da T42

Por ativo candidato (wBTC, tBTC, USDC): existe poder de congelamento do emissor, sob qual processo? Regra sob congelamento (pausa total vs pro-rata in-kind) declarada com a regra de impairment da T42. Decidir junto com o pacote §10, a T27, a T42, a T45 e a T54.

### O que o responsável pelo projeto precisa decidir (Tese 55)

1. Regra de resgate sob congelamento do colateral: pausa total, pro-rata in-kind (exige IOU do crédito congelado) ou corrida livre ao preço publicado?
2. Saldo dividido em N endereços como teto de φ, sabendo que congelamento correlacionado volta a φ=100%?
3. Mint pausa junto com o resgate sob congelamento, ou mint aberto como subsídio de entrada declarado?
4. Verificação do poder de congelamento por ativo vira critério de escolha do colateral no M4, ao lado do depeg (T54)?

## Tese 56 — Direitos acessórios do lastro: fork, airdrop e pontos são de quem? (tese radical, 2026-12-12)

**Fonte:** `teses-radicais/T56_direitos-acessorios.md` + `simulation/sim_t56_direitos_acessorios.py` (stdlib only, self-checks passam). Cenário 69 da simulação principal cruza os números. **Não é decisão tomada.**

### O que é

Perdas sobre o lastro estão precificadas (T42/T54/T55) e o rendimento deliberado também (T22); o ganho acidental grudado no lastro — fork do BTC subjacente, airdrop/pontos ao endereço do vault, distribuição sobre a margem na venue — não tem regra de propriedade. Windfall `W` não contado é impairment positivo: preço publicado errado para o outro lado e fluxo em volta da contagem transfere entre coortes. Grades de `W` (1/10/25% do NAV) sem fonte; repasse por colateral/venue é verificação do M4.

### Os números já medidos

- W=10% não contado, resgate ao publicado US$ 100 (justo US$ 110): quem sai doa — resgate de 10% transfere US$ 900 (quem fica a US$ 111,11), 50% transfere US$ 4.500 (quem fica a US$ 120,00), 90% deixa os últimos a US$ 200,00. T42 com sinal trocado: incentivo a não resgatar e a comprar DOWN barato de quem precisa sair (T40).
- Mint antes da contagem dilui se o W for fixo (fork já ocorrido): mint 10% extrai US$ 818,18 (preço justo cai a US$ 109,09), mint 50% extrai US$ 3.000 (US$ 106,67). Se o snapshot ainda não aconteceu e o W é proporcional ao saldo, o mint aumenta o próprio W (US$ 9.900) e ninguém é diluído (US$ 110,00) — fixo vs proporcional decide se há jogo de timing.
- Contar a valor de face recria a corrida: W ilíquido com haircut de 50% publica US$ 110 sobre realizável US$ 105; resgate de 10% a 110 extrai US$ 450 e deixa quem fica a US$ 104,44. Claim in-kind pro-rata (100 + claim 10) zera os dois erros, mas exige IOU destacável (mesma peça da T55).
- Venue/custodiante retendo o W custa aos holders os US$ 9.000 inteiros — maior número da tabela. W para o seguro mantém o preço a US$ 100,00 e estende a fronteira de +100% para +110% (buffer de 10% do NAV). W após NAV zero revive o DOWN a US$ 10,00 se for dos holders.

### Trade-off

A favor de tratar: regra declarativa de propriedade/contagem é barata e fecha jogo de timing e retenção silenciosa de uma vez. Contra: `W` sem fonte, termos de repasse não verificados por ativo/venue, claim in-kind é peça nova para evento talvez raro, e contar ativo ilíquido no NAV recria a corrida.

### Recomendação: verificar o repasse de fork/airdrop por colateral e venue no M4; declarar a regra de propriedade junto da T42/T55

Por colateral e venue candidatos: direitos acessórios são repassados, sob quais termos e prazos? Regra declarada (holders pro-rata quando realizável vs seguro vs claim in-kind) junto das regras de impairment (T42) e congelamento (T55). Decidir junto com o pacote §10, a T22, a T40, a T42 e a T55.

### O que o responsável pelo projeto precisa decidir (Tese 56)

1. Direitos acessórios do lastro são dos holders pro-rata, do fundo de seguro (fronteira +110% no exemplo) ou de quem reivindicar?
2. Contagem no NAV só quando realizável, a valor de face com haircut declarado, ou claim in-kind destacável até realizar?
3. Mint/resgate pausam entre snapshot e contagem quando o W é fixo, ou o jogo de timing é aceito e declarado?
4. Repasse de fork/airdrop vira critério de escolha de colateral/venue no M4, ao lado de depeg (T54) e congelamento (T55)?

## Tese 57 — Janela de migração de venue: delta 0 ou delta −2? (tese radical, 2026-12-12)

### O que é

Mover o short de venue/adapter com o vault vivo (upgrade, saída de
venue, troca da Tese 4): fechar antes deixa delta 0 durante o gap,
abrir antes deixa delta −2 durante o overlap. T27 dividiu o short
e T50 precificou margem presa; a janela da mudança em si nunca teve
número — é o único intervalo em que o delta publicado é falso por
construção. Análise completa em `teses-radicais/T57_migracao-venue.md`;
números de `simulation/sim_t57_migracao_venue.py` (self-checks OK),
cenário 70 cruza os mesmos números.

### Os números já medidos

Pacote §10, NAV US$ 90.000: com BTC ±10% na janela, gap e overlap
erram US$ 9.000 (10% do NAV) contra o alvo, em direções opostas —
mas só o overlap mata: fronteira cai de +100% para +50% (NAV US$ 0
contra alvo US$ 45.000; a +60%, shortfall bruto de US$ 18.000).
Overlap pede segunda margem: capital pré-posicionado (até outro
NAV) ou margem dividida 45/45, com cada perna 2x e equity da perna
zero a +50% (mm = 0). Tranches dividem o erro por k (k=4: US$ 2.250;
k=10: US$ 900 a +10%; fronteira do overlap em fatia +90,91% a k=10)
ao custo fixo de (k−1)·F (US$ 45 a k=10 na grade F=US$ 5 da T53) e
janela total mais longa; taxa proporcional fecha+abre é US$ 54 em
qualquer k. Migrar no settle semanal torna a taxa incremental zero
contra US$ 54 no meio da época; funding da janela é US$ 13,81/dia
no baseline (gap perde, overlap ganha dobrado). Janela presa
domina: gap de 7 dias a −10%/dia entrega US$ 90.000 contra
US$ 136.953,28 do alvo; overlap de 4 dias a +10%/dia deixa
US$ 6.462 contra US$ 48.231. Atômico fecha+abre zeraria o erro, se
algum par de venues permitir — não verificado (M4).

### Trade-off

Sequência padrão declarada (settle semanal, fecha-antes em
tranches, fluxo pausado ou precificado pelo delta real, prazo
máximo com aborto) custa quase nada; contra, migração pode ser
rara, atomicidade pode zerar o problema para algum par, e migração
forçada sob estresse não espera o calendário — aí é não-ser-o-
produto (gap) contra fronteira pela metade (overlap).

### Recomendação: declarar sequência/prazo máximo da janela no pacote §10; medir atomicidade, margem do overlap e tempo por perna no M4

### O que o responsável pelo projeto precisa decidir (Tese 57)

1. Sequência padrão é fecha-antes (delta 0, nunca mata, quebra a
   promessa na janela) ou abre-antes (delta −2, fronteira +50%)?
2. Migração só no settle semanal, ou meio de época permitido
   pagando os US$ 54 proporcionais (escalando com o NAV)?
3. Tranches com k fixo (4? 10?) apesar do custo fixo e da janela
   mais longa, ou fatia única?
4. Mint/resgate pausam durante a janela ou precificam pelo delta
   real? Prazo máximo da janela presa e regra de aborto (reabrir
   na venue velha) entram no desenho ou ficam operacionais?

## Tese 58 — Chave owner comprometida: teto de extração vs teto de destruição (tese radical, 2026-12-12)

### O que é

O WHITEPAPER §11 lista os poderes do owner de chave única e o
caminho multisig → timelock, mas nunca precificou a chave
comprometida. Lendo os contratos: **extrair** é limitado
(`setVault` travado, teto de taxa de 10 bps, saque direto só do
seguro); **destruir** não tem teto (pause + renounce trava o NAV,
`emergencyClose` mata o delta, rebalance do owner sem o guard do
keeper). Análise completa em
`teses-radicais/T58_chave-owner-comprometida.md`; números de
`simulation/sim_t58_chave_owner.py` (self-checks OK), cenário 71
cruza os mesmos números.

### Os números já medidos

NAV US$ 90.000: saque direto é só `withdrawInsurance` — US$ 900 /
4.500 / 9.000 nas grades de seguro de 1/5/10% do NAV, com o NAV
publicado imóvel (some o buffer). Mint sem lastro é US$ 0
(`VaultAlreadySet`); fim de jogo de taxa no teto de 10 bps captura
US$ 81 do fee alheio; pause + compra de 10% do supply a desconto
secundário de 25% rende US$ 2.241 (US$ 891 a 10%), pago pelo
vendedor forçado. Destruição: pause + `renounceOwnership` trava os
US$ 90.000 para sempre (perda de US$ 81.000 na grade de recuperação
de 10%); `emergencyClose` com BTC −50% entrega US$ 90.000 contra
US$ 135.000 do alvo; rebalance do owner 10/dia × 7 dias queima
US$ 13.933,52 se cada chamada re-liquidar o nocional a 0,24% do NAV
(condicional, M4). Mitigações por teto: timelock de 7 dias no saque
protege o holder (sai pagando US$ 90 de taxa), não o fundo;
multisig 2-de-3 zera uma chave só nos poderes de valor; contra o
travamento, o que limita é pause com expiração automática.

### Trade-off

Declarar a matriz de poderes por camada custa papel; contra, pause
que expira pode despausar no meio de incidente real, resgate imune
a pause remove ferramenta de emergência, e governança é Fase 3 —
sem NAV real, o risco hoje é teórico. O erro seria proteger a
camada errada: taxa já tem teto baixo; pause de chave única sem
expiração é o teto aberto.

### Recomendação: declarar matriz de poderes por camada no pacote §10; verificar rebalance repetido no M4

### O que o responsável pelo projeto precisa decidir (Tese 58)

1. Poderes de valor (saque do seguro, taxas, limites, keeper)
   ficam multisig + timelock desde o lançamento, ou chave única
   até a Fase 3 como o roadmap sugere?
2. Pause continua de chave única para emergência, mas com
   expiração automática (3 dias?) e prorrogação só multisig — ou
   pause sem expiração, aceitando o teto de destruição?
3. Resgate ganha imunidade a pause após o prazo de expiração, ou
   pause bloqueia tudo enquanto durar?
4. Rebalance do owner herda o guard do keeper (só quando
   `rebalanceNeeded()`), ou o owner mantém rebalance livre?

## Tese 59 — DOWN perdido (supply fantasma): o NAV preso que não beneficia ninguém (tese radical, 2026-12-13)

### O que é

Nenhuma tese precificava o holder perder o próprio DOWN. Ao
contrário do BTC perdido, DOWN perdido não beneficia quem fica:
o fantasma continua no `totalSupply` (preço imóvel) e o mint ao
NAV limita o prêmio de escassez. O preso acompanha o NAV e
bloqueia o sweep órfão para sempre. Análise completa em
`teses-radicais/T59_down-perdido.md`; números de
`simulation/sim_t59_down_perdido.py` (self-checks OK), cenário 72
cruza os mesmos números.

### Os números já medidos

NAV US$ 90.000: λ=10% perdido prende US$ 9.000 com preço parado
em US$ 100,00 e prêmio de escassez limitado a US$ 100,10 (mint +
10 bps); λ=25% prende US$ 22.500 e o NAV publicado superestima o
float por 1,33x. O preso segue o NAV (US$ 13.500 a BTC −50%,
US$ 4.500 a +50%). Ativos resgatando todos deixam vault fantasma
de US$ 9.000 com short 2x (US$ 18.000) e keeper a US$ 260/ano
(F=5/semana) ou US$ 2.600/ano (F=50, zera o preso em ~3,46 anos).
Perda de 1,0%/ano × 10 anos acumula 9,5618% de fantasma
(US$ 8.605,61). Sweep de inatividade para os restantes salta o
preço a US$ 111,11 e entrega os US$ 9.000 — ou confisca o cold
wallet dormente; para o seguro mantém US$ 100,00. Prova de vida
a F=5 custa 5,00% de saldo de US$ 100 e 0,05% de US$ 10.000.

### Trade-off

Declarar o destino do DOWN perdido custa papel; o silêncio atual
equivale a "preso para sempre, vault fantasma incluso". Contra o
sweep: quebra a propriedade ao portador, pune cold storage,
cobra prova de vida regressiva e cria poder novo de queima de
saldo alheio (superfície da T58). Meio-termo: sem sweep de saldo,
com encerramento do vault fantasma e resgate do seguro para o
dormente que voltar.

### Recomendação: declarar o destino do DOWN perdido no pacote §10; sem sweep de saldo salvo decisão expressa

### O que o responsável pelo projeto precisa decidir (Tese 59)

1. DOWN perdido fica preso para sempre (propriedade ao portador
   pura), ou há sweep de inatividade após X anos?
2. Se houver sweep: vai para os restantes (preço salta) ou para
   o seguro (preço parado)? Qual o prazo?
3. Regra do relógio: receber dust reseta o prazo, ou só saída
   conta? Contratos detentores (pool, colateral T38) têm exceção?
4. Vault fantasma (float ativo ~zero): encerra o short e move o
   preso ao seguro com resgate posterior, ou roda até o custo
   fixo zerá-lo?

## Tese 60 — Denominação: a unidade de US$ 100 não fica em US$ 100 (tese radical, 2026-12-13)

### O que é

O preço inicial de US$ 100 é unidade arbitrária, e nenhuma tese
precificava a deriva dela: token −1x diário compõe `(1−g)` ao dia
com BTC a `g`/dia, então alta secular moe a unidade a centavos,
queda secular infla a milhares e o arrasto de custos moe mesmo
com BTC parado. On-chain a unidade é irrelevante (18 decimais);
nas bordas (tick, ticket mínimo, exibição) não é — e corrigir
depois exige migração de token ou rebasing, fabricando o fantasma
da T59. Análise completa em `teses-radicais/T60_denominacao.md`;
números de `simulation/sim_t60_denominacao.py` (self-checks OK),
cenário 73 cruza os mesmos números.

### Os números já medidos

BTC +0,5%/dia × 365 dias (BTC 6,17x) leva o DOWN a US$ 16,05;
+1,0%/dia, a US$ 2,55 em um ano, US$ 1 em 458,2 dias e US$ 0,10
em 687,3 dias; +2,0%/dia chega a US$ 1 em 227,9 dias. BTC
−1,0%/dia infla a unidade a US$ 3.778,34 em um ano e a
US$ 10.000 em 462,8 dias. Arrasto sozinho, BTC parado:
0,18%/dia corta a US$ 51,81 em um ano; 0,30%/dia, a US$ 33,40,
chegando a US$ 1 em 1.532,8 dias; o pacote §10 (−1,55%/ano)
deixa US$ 98,45. Tick ilustrativo de US$ 0,01 é 0,01% do preço
a US$ 100, 1,00% a US$ 1 e 10,00% a US$ 0,10. Cada 10x no preço
inicial compra 229,1 dias de deriva a +1%/dia (início US$ 10 →
US$ 1 em 229,1 dias; US$ 100 → 458,2; US$ 1.000 → 687,3).
Reverse split/split 100:1 restaura US$ 100 aritmeticamente
(supply ×0,01 / ×100), mas operacionalmente é migração.

### Trade-off

Declarar a política custa papel; o silêncio atual equivale a
"nunca há split" sem ter sido escolhido. Contra gatilho de
redenominação: poder novo de migração forçada (T58), prazo que
pune o dormente (T59) e liquidez dividida entre token velho e
novo (T40). Contra preço inicial maior: só compra tempo
logarítmico, com ticket fracionário maior. A deriva só vira
problema rápido sob regimes de custo que o pacote §10 já rejeita
ou sob tendência secular — a T60 é também teste de estresse do
§10.

### Recomendação: declarar a política de denominação no pacote §10, junto com o destino do DOWN perdido (T59)

### O que o responsável pelo projeto precisa decidir (Tese 60)

1. Nunca há split/reverse-split (a unidade é o que for), ou há
   banda de redenominação (ex.: fora de US$ 1–10.000)?
2. Se houver banda: migração com qual janela, e o que acontece
   com quem não migra (fantasma T59 com resgate do seguro)?
3. Preço inicial continua US$ 100, ou maior (US$ 1.000 compra
   229 dias a +1%/dia) apesar do ticket fracionário?
4. A política vale também para o ciclo novo pós-resgate total,
   que já recomeça a US$ 100?

## Tese 61 — Fase da âncora: onde cai a fronteira do "dia" decide o resultado (tese radical, 2026-12-13)

### O que é

O BTC negocia 24/7, então o "dia" do alvo −1x diário é escolha
de relógio, e nenhuma tese precificava a fase da fronteira: a
mesma ida e volta dentro de um dia-âncora deixa o DOWN em
US$ 100, cortada no extremo compõe fatores que não se cancelam.
Análise completa em `teses-radicais/T61_fase-ancora.md`; números
de `simulation/sim_t61_fase_ancora.py` (self-checks OK),
cenário 74 cruza os mesmos números.

### Os números já medidos

Spike +50% e reversão cortado no topo: US$ 66,67 (dez repetidos:
US$ 1,73). Crash −50% e reversão cortado no fundo: US$ 0 — o
segundo dia é +100% e o token morre com o BTC de volta ao
início; corte no fundo é sempre pior que no topo do mesmo
tamanho (−20%: US$ 90,00 vs US$ 93,33). Fase uniforme: excursão
de 2h tem 8,33% de conter a fronteira (esperado do crash:
US$ 91,67); 12h, US$ 50,00. Coortes defasadas (estilizado: 1 de
N cortada) diluem o crash para US$ 50,00 (N=2), US$ 75,00 (N=4)
e US$ 95,83 (N=24), ao preço de N lotes de keeper (T53) e
liquidez fragmentada (T40).

### Trade-off

Declarar a fase custa papel; defasar compra seguro de fase com
custo fixo e fragmentação, e a promessa vira média de fases.
Sem medição por fase no M9, a hora da âncora é escolha cega —
e fronteira fixa conhecida concentra front-running (T31).

### Recomendação: declarar a política de fase no pacote §10 (hora, atraso do keeper, coortes ou não), com medição por fase no M9

### O que o responsável pelo projeto precisa decidir (Tese 61)

1. Qual hora de âncora (UTC) e com qual critério?
2. Keeper atrasado: fronteira desloca ou ancora no preço da
   hora marcada?
3. Coortes defasadas (2/4/24) valem custo e fragmentação?
4. Resultado por fase reportado no backtest do M9?

## Tese 62 — Liquidez secundária: quem paga a saída no AMM (tese radical, 2026-12-13)

### O que é

Mint/resgate ao NAV é a saída primária e a T40 precifica o desconto
secundário, mas ninguém precificava o provedor de liquidez. Um pool
de produto constante DOWN/USDC faz o LP vender DOWN quando ele
valoriza (BTC cai) e comprar quando desvaloriza (BTC sobe): o LP fica
short do movimento inverso. Análise completa em
`teses-radicais/T62_liquidez-amm.md`; números de
`simulation/sim_t62_liquidez_amm.py` (self-checks OK), cenário 75
cruza os mesmos números.

### Os números já medidos

Pool de US$ 90.000 (450 DOWN a US$ 100 + US$ 45.000): IL contra
segurar de −2,02% (−US$ 2.272,96) a DOWN US$ 150 (BTC −50%) e
−5,72% (−US$ 3.860,39) a DOWN US$ 50 (BTC +50%); −0,11% no 91,23 do
cenário 3 e −42,50% a DOWN US$ 10 — com a deriva secular para baixo
(T60), o IL não se desfaz. Só vendas até ~US$ 45 batem a taxa de
resgate de 0,10%; saída de US$ 9.000 desconta 16,67% (US$ 1.500) e
exigiria lado DOWN de US$ 8.991.000 (99,9x o NAV) para custar
≤0,10%. Cobrir o IL do dia +50% só com taxas exige volume de
85,79x/14,30x/4,29x o pool a taxas de 0,05/0,30/1,00% (grades).
POL do seguro (5% do NAV semeando 5% do pool) queima US$ 193,02 —
4,29% do fundo — no dia BTC +50%: correlação errada.

### Trade-off

Mercado secundário é conveniência de ticket pequeno, não
profundidade: sem incentivo o LP não vem (ou sai no movimento
grande); com incentivo, o custo é diluição/caixa orçado contra o IL;
com POL do seguro, o fundo paga pela liquidez no dia em que pode ser
chamado.

### Recomendação: declarar no pacote §10 que a saída prometida é o resgate ao NAV, sem promessa nem incentivo padrão a mercado secundário e sem POL do seguro salvo decisão expressa

### O que o responsável pelo projeto precisa decidir (Tese 62)

1. O produto promete mercado secundário ou só resgate ao NAV?
2. Incentivo a LP externo entra no orçamento? Teto?
3. Fundo de seguro pode semear pool (POL) sabendo da correlação?
4. Faixa concentrada em torno do NAV ou produto constante simples,
   se houver pool oficial?

## Tese 63 — Fatiamento da taxa: o resgate em fatias de 999 sats era grátis (tese radical, 2026-12-13)

### O que é

A taxa de mint é cobrada em DOWN (18 decimais) e a de resgate em
wBTC (8 decimais), as duas com divisão com piso. A 10 bps, resgate
com bruto abaixo de 1.000 sats pagava taxa zero: fatiar 1 BTC em
100.101 pedaços de 999 sats apagava os US$ 90 de taxa. Análise
completa em `teses-radicais/T63_fatiamento-taxa.md`; números de
`simulation/sim_t63_fatiamento_taxa.py` (self-checks OK), cenário 76
cruza os mesmos números. **Bug corrigido nesta rodada:** taxa com
teto (ceil) nos dois lados + teste novo (suíte 139 passed).

### Os números já medidos

Maior fatia sem taxa: 999 sats (US$ 0,8991) a 10 bps, 1.999 sats
(US$ 1,7991) a 5 bps; o mint não tinha o problema (depósito mínimo
de 1 sat cunha 9×10¹² wei de DOWN bruto; fatiar mint economiza
<1 wei/chamada). Fatiar 1 BTC: 100.101 chamadas a taxa zero, ou
50.026 fatias de 1.999 sats pagando US$ 45,02, contra US$ 90 do
resgate único. A economia por chamada extra é no máximo 1 sat —
gas de equilíbrio US$ 0,000899/chamada: a US$ 0,0001/chamada lucra
US$ 79,99, a US$ 0,001 já perde. Com o ceil aplicado, a fatia de
999 sats paga 1 sat e o fatiamento de 1 BTC paga 100.101 sats,
mais que o resgate único; resgate mínimo sobe de 1 para 2 sats
brutos. Poeira de arredondamento: <1 sat/resgate, até US$ 90 em
100 mil resgates a favor dos restantes.

### Trade-off

Ceil custa no máximo 1 sat por operação ao usuário honesto e fecha
o fatiamento em qualquer custo de gas; taxa em DOWN seria simétrica
mas muda a contabilidade; ticket mínimo exclui o pequeno; não
corrigir deixava a receita do seguro opcional para quem fatiar via
contrato se o custo marginal caísse abaixo de 1 sat.

### Recomendação: manter o ceil aplicado e declarar no pacote §10 que taxas arredondam para cima, com resgate mínimo de 2 sats brutos explícito

### O que o responsável pelo projeto precisa decidir (Tese 63)

1. Ceil mantido, ou prefere taxa de resgate em DOWN?
2. Ticket mínimo de resgate além dos 2 sats do ceil?
3. Lote semanal pode fatiar resgates agregados? Quem fica com a
   economia de arredondamento?
4. Poeira de arredondamento acumulada: seguro ou detentores?

## Tese 64 — Erro de oráculo dentro da banda: 1% de preço vira 19% de NAV perto da fronteira (tese radical, 2026-12-13)

### O que é

O vault aceita o primário até 1% longe do secundário (limite
estrito) e precifica mint, resgate e rebalanceamento pelo
primário. A T49 mediu o preço parado; a T64 mede o erro dentro da
banda aceita, sem pausa: como `NAV = NAV0·(2 − P/P0)`, o erro de
NAV é o erro de preço vezes `x/(2−x)`, `x = P/P0`. Análise
completa em `teses-radicais/T64_erro-oraculo-fronteira.md`;
números de `simulation/sim_t64_erro_oraculo_fronteira.py`
(self-checks OK), cenário 77 cruza os mesmos números. Nada
aplicado ao contrato nesta rodada.

### Os números já medidos

Amplificação `x/(2−x)`: 0,33x em x = 0,5, 1,00x na âncora, 1,11x
em x = 1,05, 1,35x em x = 1,15, 3,00x em x = 1,5, 7,00x em
x = 1,75, 19,00x em x = 1,9, 199,00x em x = 1,99 — em dólar o
erro quase não cai (US$ 900 na âncora, US$ 1.791 em x = 1,99).
Resgate f = 10% na borda da banda extrai US$ 180 constantes em
qualquer x (0,20% do NAV verdadeiro na âncora, 20,00% em
x = 1,99); a taxa de 10 bps cobre 1/38 disso em x = 1,5. Resgate
total em x = 1,99 paga US$ 2.700 contra NAV verdadeiro de US$ 900.
Mint é limitado pelo circuit breaker (x ≲ 1,15): US$ 9.000 lucram
US$ 191,59 em x = 1,15. Rebalanceamento cristaliza: em x = 1,9
grava US$ 7.290 (−19,00%) ou US$ 10.693,07 (+18,81%) contra
US$ 9.000 verdadeiros, permanente. Morte falsa: NAV lido zero a
partir de x verdadeiro 1,9802 com NAV verdadeiro de US$ 1.782,18
(mint `NavZero`, resgate `InsufficientOutput`, rebalance grava 0 e
fecha o short — recuperação depende do adapter, M4; no mock o
settle drena com teto no saldo). Morte mascarada: x = 2 lê NAV
US$ 1.782,18 e o resgate total paga US$ 1.800 inexistentes. Com
keeper pontual no desvio de 5%, x ≲ 1,05 e a amplificação ≲ 1,11x
— a amplificação grande exige keeper atrasado (T35) ou salto
rápido, correlacionado com print menos confiável. Banda para erro
de NAV ≤ 1%: 0,333% em x = 1,5, 0,053% em x = 1,9 — a atual é
3x–199x larga demais para esse teto.

### Trade-off

Banda escalada por x expressa o risco mas pausa o resgate perto
da fronteira; preço conservador por operação protege quem fica
mas separa os preços do `_settle`; guarda de terminal (segundo
print para zerar o NAV) é barata e ataca só a morte
falsa/mascarada; mediana de 3 fontes tira o preço do extremo da
banda ao custo de uma terceira fonte (M4); declarar sem mudar
mantém o número lido sendo o do preço, não o do NAV.

### Recomendação: teto declarado em erro de NAV com banda escalada por x + guarda de terminal, junto do pacote §10

### O que o responsável pelo projeto precisa decidir (Tese 64)

1. Teto em erro de NAV com banda escalada por x, ou banda fixa de
   preço com a amplificação declarada?
2. Perto da fronteira (x > 1,5?): pausa fluxo, pausa só
   rebalanceamento, ou preço conservador por operação?
3. Guarda de terminal: segundo print confirmatório para settle
   que zera o NAV — atraso e divergência máxima de quanto?
4. Terceira fonte com mediana vale o custo?

## Tese 65 — Vault zumbi: a saída em massa deixa quem fica pagando o custo fixo (tese radical, 2026-12-13)

### O que é

Todo custo proporcional encolhe quando detentores resgatam; o
custo fixo por lote `F` (gás + mínimo do keeper, T53) não. Se uma
fração `f` do supply resgata, quem fica herda o mesmo `F` sobre
um NAV reduzido a `(1−f)` — externalidade da saída sem impairment
nenhum. Análise completa em `teses-radicais/T65_vault-zumbi.md`;
números de `simulation/sim_t65_vault_zumbi.py` (self-checks OK),
cenário 78 cruza os mesmos números. Nada aplicado ao contrato.

### Os números já medidos

NAV0 = US$ 90.000, lote semanal, taxa de resgate de 10 bps retida
no NAV, BTC parado. A F = US$ 5/semana o drag fixo vai de
0,2889%/ano (ninguém sai) a 0,5772% (saída de 50%, NAV restante
US$ 45.045), 2,8631% (90%, US$ 9.081), **26,2865% (99%,
US$ 989,10 — zera em 3,80 anos com BTC parado)** e 144,5167%
(99,9%, US$ 179,91 — 0,69 ano). A F = US$ 50, saída de 99% dá
262,87%/ano e morte em 0,38 ano. A taxa retida pré-financia no
máximo ~18 semanas de F = US$ 5 (US$ 89,10 a f = 99%): transferência
única contra custo recorrente. A recompensa do keeper de 0,1% do
NAV (grade T35) para de cobrir `F` após saída de **94,54% a
F = US$ 5** e de **44,49% a F = US$ 50** — o zumbi também fica sem
rebalanceamento. Internalizar um ano de F = US$ 5 via taxa de saída
exige 57,78 bps (f = 50%) a 29,18 bps (f = 99%), 3–6x o teto de
10 bps. O piso de wind-down onde o drag fixo iguala o custo
proporcional do pacote (1,55%/ano) é NAV de **US$ 16.774,19 a
F = US$ 5** (saída de 81,44%); a F = US$ 50 o piso (US$ 167.741,94)
fica acima do NAV0 do modelo — o vault já nasce abaixo dele.

### Trade-off

Wind-down declarado (piso → encerramento pro-rata) protege quem
fica mas força saída e cria penhasco que um detentor grande pode
usar para matar o vault; taxa internalizante quebra o teto de
10 bps; keeper com piso em dólar acelera a morte que evita; lote
mensal adaptativo muda a promessa para quem ficou; declarar sem
mudar deixa o encerramento por inanição.

### Recomendação: NAV piso de wind-down declarado como função de F (medido no M4), com prazo de cura, junto do pacote §10

### O que o responsável pelo projeto precisa decidir (Tese 65)

1. NAV piso de wind-down com encerramento pro-rata, ou o vault pode
   encolher até zero?
2. Cruzar o piso encerra o produto de todos — quórum/prazo de cura
   (mint novo reverte o wind-down)?
3. Taxa de saída internalizante (29–58 bps nas grades) acima de
   limiar de fluxo, ou teto de 10 bps inegociável?
4. Keeper com piso em dólar pago pelo seguro, lote mensal
   adaptativo, ou nenhum dos dois?

## Tese 66 — Realimentação do fluxo: o vault negocia a favor do movimento (tese radical, 2026-12-13)

### O que é

A T43 precificou impacto como custo por trade; o laço ficou de
fora. O delta do rebalanceamento é pró-cíclico — BTC sobe, o vault
compra cobertura; BTC cai, vende mais short — e o trade em US$ é
exato: `|trade| = k·NAV0·|r|`, com **k = 4** no desenho base
(colateral BTC + short 2x) e **k = 2** no pacote §10 (USDC + 1x).
Com impacto linear `η` por fração do ADV negociada, todo movimento
exógeno é amplificado por `A = 1/(1−g)`, `g = η·k·NAV/ADV`; o
rally exógeno que mata cai para `1−g` e o arrasto escala com `A²`.
Análise completa em `teses-radicais/T66_realimentacao-fluxo.md`;
números de `simulation/sim_t66_realimentacao_fluxo.py` (self-checks
OK), cenário 79 cruza os mesmos números. Nada aplicado ao contrato.

### Os números já medidos

NAV0 = US$ 90.000: r = ±50% negocia US$ 180.000 de delta no base
(2x o NAV), US$ 90.000 no pacote; r = ±10% negocia US$ 36.000 /
US$ 18.000. A `η = 0,10` e ADV = US$ 2 bi/dia (grades ilustrativas),
A vai de 1,0000 (NAV US$ 90 mil) a 1,0183 (US$ 90 mi) e **1,2195
(US$ 900 mi)** no base — pacote: 1,0091 e 1,0989. A η = 0,20 e
US$ 900 mi, A = **1,5625**. NAV crítico (g = 1): US$ 5 bi base /
US$ 10 bi pacote. Tetos: A ≤ 1,01 pede NAV ≤ **US$ 49,5 mi** base
(US$ 99,0 mi pacote); A ≤ 1,05 pede ≤ US$ 238,1 mi (US$ 476,2 mi).
A US$ 900 mi um rally exógeno de **+82%** já mata via amplificação
(pacote +91%); A² = 1,4872 piora o arrasto ~49% antes de taxas.
Fatiar em 10 com decaimento total do impacto leva A a 1,0183;
impacto permanente anula o ganho. No livro em estresse (ADV/4,
η = 0,20) A = 1,1682 já a US$ 90 mi e g = 1,44 a US$ 900 mi (sem
ponto fixo no modelo linear); o teto A ≤ 1,05 no estresse cai para
~US$ 29,8 mi. Nas grades centrais o teto da T43 (~US$ 24,5 mi)
amarra antes — a realimentação é o limite de cauda, não o médio, e
o `g` relevante soma o fluxo de outros produtos na mesma direção.

### Trade-off

Teto por orçamento de amplificação protege a cauda mas fecha o mint
e exige medir η/ADV (M4); execução fatiada ganha só se o impacto
decair e custa atraso de hedge + previsibilidade (T31); limiar de
5% do keeper reparte sem reduzir o total se o impacto for
permanente; declarar sem mudar entrega −1x do movimento amplificado
sem aviso. O pacote §10 dobra todos os tetos (k = 2).

### Recomendação: teto de mint declarado também como orçamento de amplificação no g de estresse + delta-only obrigatório no adapter, junto do pacote §10

### O que o responsável pelo projeto precisa decidir (Tese 66)

1. Orçamento de amplificação máximo de quanto — medido no g médio
   ou no g de estresse (livro fino)?
2. Execução do delta fatiada como requisito do adapter, ou execução
   única com o A declarado?
3. Delta-only obrigatório (nunca fechar/reabrir o nocional cheio
   como ordens separadas)?
4. Fluxo agregado de outros produtos entra no teto próprio, ou o
   vault declara que não controla o g total?

## Tese 67 — Governança com supply elástico: o voto é alugável (tese radical, 2026-12-13)

### O que é

A Fase 3 planeja "governança com timelock" (whitepaper §11; T58
precificou a chave owner), mas nenhum documento diz **qual token
vota**. Se for o DOWN, o supply elástico e resgatável ao NAV faz o
poder de voto ser **alugável**: deposita BTC, minta a maioria,
vota, resgata — o capital volta e o custo é só a taxa de ida e
volta. Análise completa em
`teses-radicais/T67_governanca-supply-elastico.md`; números de
`simulation/sim_t67_governanca_supply_elastico.py` (self-checks OK),
cenário 80 cruza os mesmos números. Nada aplicado ao contrato.

### Os números já medidos

NAV0 = US$ 90.000, supply 900 DOWN a US$ 100, taxa 10 bps/lado.
Comprar a maioria ao NAV custa US$ 45.000 na base, US$ 67.500 após
BTC −50% e **US$ 22.500 após BTC +50%** (US$ 4.500 após +90%) —
controle mais barato no estado de estresse. Mintar 50% do supply
pós-mint exige depósito igual ao NAV (US$ 90.000, porque o mint
dilui o atacante), mas o custo líquido com BTC parado é
**US$ 179,91** (US$ 89,98 a 5 bps/lado); via flash loan, na grade
ilustrativa de 9 bps, **US$ 260,91** sem capital próprio, se o
snapshot lê saldo corrente. Timelock sozinho não defende: com
resgate livre durante a espera, o custo é o mesmo US$ 179,91.
Lock até a execução expõe o atacante ao −1x do depósito: BTC +10%
custa US$ 9.000 (BTC −10% ganha US$ 9.000 — aposta, não custo
certo); o lateral cobra sempre, US$ 7.889,66 em 10 dias a ±10%
(cenário 3) e US$ 1.053,03 em 30 dias a ±2% (cenário 18). Poder
ponderado por tempo (cap 30 dias) limita o mint-majoritário a
**3,23%** do poder no dia 1 e 18,92% no dia 7; superar holders
temperados no dia 7 exige depósito de US$ 385.714 (4,3x o NAV).
Sem quorum e com turnout de 10%, mintar 91 DOWN (depósito
US$ 9.100, custo US$ 18,19) vence qualquer votação; quorum de 20%
sobe o piso para depósito de US$ 22.500, custo US$ 44,98.

### Trade-off

Token de governança separado de supply fixo precifica o controle
em valor de mercado, sem mint nem flash, mas cria poder sem
exposição ao produto e a distribuição inicial vira a decisão real.
DOWN com poder ponderado + quorum mantém um token só e torna o
ataque rápido caro em depósito, mas holder novo vota fraco por
30 dias e o ataque paciente volta a ~0,20% do NAV mais arrasto.
Lock até a execução é simples, mas simétrico e hedgeável por fora.
Multisig permanente pode ser o ponto final honesto neste tamanho.
E o viés de fundo: holder de DOWN lucra com BTC caindo — é
governança de vendidos votando taxa, seguro e limites.

### Recomendação: decidir o ativo votante antes da Fase 3 — se DOWN votar, poder ponderado por tempo + quorum declarados, nunca snapshot corrente puro

### O que o responsável pelo projeto precisa decidir (Tese 67)

1. Qual ativo vota — DOWN, token separado de supply fixo, ou
   multisig permanente sem voto de holder?
2. Se DOWN votar: cap da ponderação por tempo de quantos dias, e
   quorum de quanto?
3. Lock até a execução exigido, ou timelock só como atraso
   declarado sem defesa contra aluguel?
4. O viés de vendido dos holders é declarado e restringe quais
   parâmetros a governança pode mudar?

## Tese 68 — DOWN como colateral: o loop recursivo e a dívida em BTC (tese radical, 2026-12-13)

### O que é

Nenhum documento diz o que acontece quando o DOWN vira colateral
num mercado de empréstimo: mintar, depositar, tomar BTC
emprestado, mintar mais — o loop recursivo transforma o −1x em
−1/(1−λ)x sobre o capital próprio, fora do controle do vault. O
agravante específico: a dívida é em BTC e o colateral é inverso ao
BTC, então numa alta as duas pernas se movem contra o tomador ao
mesmo tempo (colateral ×(1−r), dívida em USD ×(1+r)). Análise
completa em `teses-radicais/T68_down-colateral-loop.md`; números
de `simulation/sim_t68_down_colateral_loop.py` (self-checks OK),
cenário 81 cruza os mesmos números. Nada aplicado ao contrato.

### Os números já medidos

E = US$ 90.000, limiar de liquidação 85% e demais grades
ilustrativas sem fonte. LTV 50/65/75% dão DOWN bruto de
US$ 180.000 / US$ 257.142,86 / US$ 360.000 (−2,00x / −2,86x /
−4,00x), montar+desmontar por US$ 360–720 em taxas. A alta que
liquida com dívida em BTC é **+25,93% / +13,33% / +6,25%**,
contra +41,18% / +23,53% / +11,76% com dívida em USD — a dívida
em BTC liquida com ~63% do movimento. Sobreviver ao dia de
referência +50% exige LTV ≤ **28,33%** (−1,40x no máximo);
sobreviver a +90%, LTV ≤ 4,47%. BTC −50% leva o capital a
US$ 225.000 (2,50x) a LTV 50% e US$ 405.000 (4,50x) a 75% — é
por isso que o loop vai existir. Na liquidação a LTV 50% restam
US$ 20.000 (−77,78%), US$ 14.333,33 após o bônus de 5% na grade.
Juros de 5%/ano sobre a dívida custam 5,00–15,00%/ano sobre o
capital. Dois dias de +10% liquidam o loop de 65% (LTV 97,10%,
capital US$ 6.042,86). Cascata: loopers a 30% do supply
resgatando na liquidação fazem o vault recomprar 2x o resgate
(T66) — empurrão de +0,27% no BTC a NAV US$ 90 mi e **+2,70%** a
US$ 900 mi, suficiente para liquidar a faixa seguinte.

### Trade-off

O vault não controla mercados externos: DOWN líquido e
transferível será listado como colateral com algum LTV, e a
fronteira vira fato de mercado. Alavancas indiretas: publicar
r*(λ) e o LTV máximo honesto como guia de listagem; declarar no
whitepaper que loop além de −1x não é o produto e morre antes da
fronteira do vault; contar loopers como resgate correlacionado na
alta no livro de estresse. Restringir transferibilidade quebra
composabilidade. Nada impede o loop — precifica e declara.

### Recomendação: publicar a fronteira r*(λ) e o LTV máximo de 28,33% antes de qualquer listagem, e declarar o loop fora da promessa −1x

### O que o responsável pelo projeto precisa decidir (Tese 68)

1. Publicar r*(λ) e LTV máximo recomendado como guia de listagem,
   ou silêncio?
2. Whitepaper declara o loop como fora da promessa −1x?
3. Transferibilidade irrestrita é premissa fechada?
4. Livro de estresse conta resgate correlacionado de loopers
   junto com a T66?

## Tese 69 — DOWN como hedge de receita futura em BTC (tese radical, 2026-12-13)

### O que é

A T39 tratou o estoque de BTC já detido; quem vai **receber** BTC
(minerador, prestador pago em BTC) com custos em USD quer travar o
valor da receita. Comprar DOWN no nocional da receita dá delta −1
no primeiro dia, mas exige capital de 100% do nocional e o hedge
estático é long gamma. Análise completa em
`teses-radicais/T69_hedge-receita-futura.md`; números de
`simulation/sim_t69_hedge_receita.py` (self-checks OK), cenário 82
cruza os mesmos números. Nada aplicado ao contrato.

### Os números já medidos

Receita de 1 BTC, alvo US$ 90.000. Um dia: **US$ 90.000 exatos** a
BTC −50% e a +50% (taxas US$ 180). Tendência paga dos dois lados:
+10%/dia ×7 = US$ 128.431,26; −10%/dia ×10 = US$ 174.817,88.
Lateral volátil sangra: **US$ 7.889,66 em 10 dias** e
US$ 21.654,71 em 30. Capital de 100% do nocional contra margem de
20% de perp na grade — custo de oportunidade de US$ 3.600/ano
(4,00% do nocional) a 5%/ano. BTC +100% num dia: US$ 90.000 exatos,
sem folga. Receber só 0,5 BTC com hedge cheio: US$ 67.500 na queda
de 50% e **US$ 22.500** na alta de 50% — erro de quantidade vira
aposta descoberta.

### Trade-off

Contra o perp curto, o DOWN perde em eficiência de capital e ganha
em não ter chamada de margem nem venue. Como hedge de fluxo não é
seguro de receita: é posição convexa financiada integralmente, que
precisa ser dimensionada pela receita mínima garantida.

### Recomendação: documentar o uso com a tabela honesta e o dimensionamento pela receita mínima, sem vender como seguro

### O que o responsável pelo projeto precisa decidir (Tese 69)

1. Documentar hedge-de-receita no whitepaper, ou não mirar esse
   público?
2. Guia pela receita mínima garantida entra na documentação?
3. Comparação publicada com perp curto (capital × margem)?

## Tese 70 — BTC + DOWN 50/50 rebalanceado: um dólar sintético? (tese radical, 2026-12-13)

### O que é

A T39 rebalanceava só a perna DOWN contra 1 BTC fixo (hedge, exige
buffer). Aqui as **duas** pernas negociam: 50/50 BTC/DOWN,
rebalanceado todo dia vendendo o vencedor. O retorno bruto diário
é zero por construção — caixa sintético sem emissor de fiat.
Análise completa em `teses-radicais/T70_dolar-sintetico.md`;
números de `simulation/sim_t70_dolar_sintetico.py` (self-checks
OK), cenário 83 cruza os mesmos números. Nada aplicado ao
contrato.

### Os números já medidos

US$ 90.000 em 50/50: BTC −50%, +50%, +99% e até +100% num dia
deixam **US$ 90.000** exatos; +150% deixa US$ 112.500 mas mata o
vault (sem DOWN novo para o ajuste). Ajuste diário = |r|/2 da
carteira; taxas de 10 bps nas duas pernas arrastam **0,72%/ano**
a |r| = 2%/dia (US$ 89.351,76 em 365 dias), 1,77%/ano a 5%,
3,42%/ano a 10%. Estático não é caixa: −4,38% (US$ 86.055,17) no
lateral volátil de 10 dias, contra −0,10% rebalanceado líquido.
O carry líquido é o funding do short (1x a carteira): +3 bps/dia
rende **+11,57%/ano** com BTC parado, −3 bps/dia custa
**−10,37%/ano**, −10 bps/dia −30,59%/ano; equilíbrio contra as
taxas a |r| = 2% é +0,20 bps/dia. As duas pernas são wBTC:
depeg de 13% custa os 13% cheios (US$ 78.300), sem diversificação.

### Trade-off

A matemática fecha e o custo mecânico é baixo, mas não é
stablecoin: é posição de carry com sinal incerto, exige ajuste
diário no preço da âncora, morre como produto no dia de +100% e
concentra 100% do risco de wrapper. Como uso documentado com a
tabela de funding é honesto; como "stablecoin sem fiat" repete a
venda enganosa que a T39 recusou.

### Recomendação: documentar como caixa sintético com a tabela de funding, nunca como stablecoin

### O que o responsável pelo projeto precisa decidir (Tese 70)

1. Documentar o uso caixa-sintético 50/50, ou não mirar esse
   público?
2. A palavra "stablecoin/caixa" fica proibida sem a tabela de
   funding ao lado?
3. Serviço de rebalanceamento automático (o da T39) no desenho,
   ou só a receita publicada?

Decidir junto com a T39, a T54/T55 e o pacote §10.

## Tese 71 — Hedge cruzado: DOWN protegendo altcoin (tese radical, 2026-12-13)

### O que é

A T39/T69 protegiam BTC. Aqui o DOWN protege altcoin: modelo de um
fator `r_alt = beta·r_btc + eps` (grade ilustrativa, beta = 1,2),
US$ 90.000 em altcoin + h·US$ 90.000 em DOWN, capital total
90.000·(1+h). Análise completa em
`teses-radicais/T71_hedge-cruzado-altcoin.md`; números de
`simulation/sim_t71_hedge_cruzado.py` (self-checks OK), cenário 84
cruza os mesmos números. Nada aplicado ao contrato.

### Os números já medidos

h = beta zera o fator: **US$ 108.000 de DOWN para US$ 90.000 de
altcoin, capital total US$ 198.000**; crash limpo (BTC −50%,
eps = 0) fecha em US$ 198.000 exatos. Variância removível:
**59,02%** a sigma_btc = sigma_eps = 2%/dia (vol 3,12% → 2,00%;
39,02% se sigma_eps = 3%). O eps atravessa inteiro: BTC −50% com
eps −10% fecha US$ 189.000 (−4,55%); alt caindo sozinha (eps −30%)
ou ficando para trás na alta (BTC +50%, eps −30%) fecha
US$ 171.000 (−13,64%). Lateral ±10% por 10 dias sangra
**US$ 187.554,87 (−5,28% do capital total)**; funding de
equilíbrio +48,36 bps/dia, fora de qualquer grade. Erro de beta:
real 0,8 ganha p/ US$ 216.000 no crash, real 1,6 cai p/
US$ 180.000, salto p/ 1,8 na cauda fecha US$ 171.000.

### Trade-off

Matemática de fator correta, promessa simples falsa: 2,2x o
capital, ~41% da variância fora do alcance, choque próprio sem
proteção, decay multiplicado por h e beta que salta na cauda.
Pode ser o maior mercado endereçável do DOWN — documentado com a
tabela de basis risk; vendido como "proteja seu ETH", engana.
Produto irmão −1x por ativo resolve o basis e multiplica
vault/venue/liquidez (T41).

### Recomendação: documentar como hedge do fator BTC com tabela de basis risk, nunca como seguro de altcoin

### O que o responsável pelo projeto precisa decidir (Tese 71)

1. Documentar o uso hedge-cruzado, ou não mirar esse público?
2. Medir beta/correlação reais (M9) antes de qualquer número
   público, ou publicar só a grade declarada?
3. Produto irmão −1x ETH (e outros) entra no mapa, ou DOWN é só
   BTC e o basis é do usuário?

Decidir junto com a T39, a T41 e o pacote §10.

## Tese 72 — Venda de variância: o funding é prêmio, sigma² é o sinistro (tese radical, 2026-12-13)

Arquivo: `teses-radicais/T72_venda-de-variancia.md`; números de
`simulation/sim_t72_variancia.py` (self-checks OK), cenário 85
cruza os mesmos números. Nada aplicado ao contrato.

E[log fator DOWN] ≈ −mu − sigma²/dia: com mu=0 o detentor
paga a variância realizada inteira (ciclos exatos de retorno
ao início: 3,92/23,87/91,75 bps/dia a ±2%/5%/10%, cenários
18/23/3). Arrasto anual sobre US$ 90.000: sigma=2%/dia →
US$ 77.774,19 (−13,58%); 3% → US$ 64.800,26 (−28,00%); 4% →
US$ 50.189,69 (−44,23%) — também a queda do BTC necessária só
para empatar. Funding de equilíbrio f*=sigma²/2 (2,00/4,50/
8,00 bps/dia a sigma=2%/3%/4%); +3 bps/dia (baseline 2025) é
prêmio para vol implícita de 2,45%/dia, +1,5 bps/dia (ordem
de 2026) para só 1,73%/dia. A f=+3 bps/dia e sigma=3% fecha
US$ 80.665,39 (−10,37%); a f=+1,5, mesmo sigma=2% perde
(−3,58%). O par (funding, sigma de equilíbrio sqrt(2f)) é a
unidade mínima de divulgação; o gate da T29 deveria comparar
funding com variância realizada recente, não limiar fixo.

### Recomendação: publicar sigma de equilíbrio sqrt(2f) ao lado do NAV; funding isolado não é divulgação

### O que o responsável pelo projeto precisa decidir (Tese 72)

1. Publicar sigma de equilíbrio (diária/anualizada) ao lado
   do NAV, ou manter só funding/decay histórico?
2. Gate da T29 passa a ser funding vs variância realizada
   recente, ou continua limiar fixo de bps?
3. Divulgação de venda de variância entra no whitepaper como
   risco nomeado, ou fica só na documentação de teses?

Decidir junto com a T15, a T29 e o pacote §10.

## Tese 73 — Tamanho da posição: a fração de Kelly (tese radical, 2026-12-13)

Arquivo: `teses-radicais/T73_tamanho-kelly.md`; números de
`simulation/sim_t73_kelly.py` (self-checks OK), cenário 86
cruza os mesmos números. Nada aplicado ao contrato.

Fração constante w em DOWN (resto em caixa): g(w) = w·a −
w²·sigma²/2, a = −mu − sigma²/2 + 2f, w\* = a/sigma²; g(1)
reproduz a T72. Com mu=0, só sigma=2%/dia com f=+3 bps/dia
justifica w\*=1,00 (+7,57%/ano bruto); sigma=3%/f=+3 pede
w\*=0,167 (+0,46%/ano contra −10,37%/ano em w=1) e
sigma=2%/f=+1,5 pede w\*=0,25 (+0,46% contra −3,58%). Sem
prêmio de funding e sem visão bearish, w\* bruto é −0,5 em
qualquer sigma — Kelly manda zero. Visão bearish libera
devagar (mu=−5 bps/dia a sigma=3%/f=+1,5: w\*=0,389), e o
erro de estimar mu domina: 1 bp/dia de erro move w\* de
0,25 a sigma=2%; mu=+1,5 bp/dia zera o w\* da grade central.
Meio-Kelly captura 75% do crescimento com metade da vol;
manter w todo dia custa ~27% do g(w\*) central a 10 bps de
giro (banda/semanal corta). Em w=1 sem prêmio, P(lucro em
365d) é 35,12% a sigma=2% e 28,33% a sigma=3%.

### Recomendação: publicar w\* implícito ao lado do NAV; DOWN é tamanho tático, não alocação cheia — invólucro de fração constante se quiser o detentor de longo prazo

### O que o responsável pelo projeto precisa decidir (Tese 73)

1. Publicar a fração w\* implicada pelo funding/sigma
   correntes ao lado do NAV (junto da sigma de equilíbrio
   da T72), ou manter só a promessa −1x?
2. Produto de fração constante com banda de rebalanceamento
   (primo da T70) entra no desenho, ou o token puro basta?
3. Divulgação de tamanho (w\*=0 sem prêmio/visão) entra no
   whitepaper como risco nomeado, ou fica nas teses?

Decidir junto com a T39, a T70, a T72 e o pacote §10.

## Tese 74 — Reserva anti-liquidação de empréstimo com colateral BTC (tese radical, 2026-12-13)

Arquivo: `teses-radicais/T74_reserva-antiliquidacao.md`; números
de `simulation/sim_t74_reserva_antiliquidacao.py` (self-checks
OK), cenário 87 cruza os mesmos números. Nada aplicado ao
contrato.

Tomador com 1 BTC a US$ 90.000 de colateral, dívida de
US$ 45.000 (LTV 50%), limiar de liquidação de 75% (sem reserva
liquida a US$ 60.000). Reserva de emergência C deployada no
estresse: com C = US$ 22.500 (= L/2) em DOWN, a reserva vale a
dívida inteira se o BTC zerar num dia — preço de liquidação
US$ 0, contra US$ 30.000 do mesmo C em caixa e US$ 48.000 em
+BTC de colateral (a pior reserva: cai junto). C = US$ 18.000
em DOWN liquida a US$ 16.363,64 (−81,8%). No crash de
−10%/dia × 10, patrimônio de US$ 44.740,27 (reserva DOWN)
contra US$ 8.881,06 (caixa) e liquidação no caminho (+BTC). O
prêmio: alta de +50% num dia custa US$ 11.250 contra o caixa;
lateral volátil de 30 dias derrete a reserva para
US$ 17.086,32 (fator 0,7594) e, após choque de −50%, o LTV
pós-repagamento já é 43,05% (90 dias de lateral: 67,16%) —
top-up periódico é obrigatório, e juros de 8%/ano sobem o C
necessário para US$ 24.300 em 1 ano. O furo: reserva fora do
protocolo não entra no LTV — BTC −40% num dia liquida a LTV de
83,33% apesar de a reserva valer US$ 31.500; perder a corrida
para o bot custa o bônus (US$ 2.250 na grade de 5%) e a
posição.

### Recomendação: produto nomeável (reserva dimensionada em L/2 com top-up e preço de liquidação P\* divulgado), mas só com deploy automático — escrow com gatilho de LTV ou DOWN como colateral com haircut; reserva manual é a T39 com o furo da corrida aberto

### O que o responsável pelo projeto precisa decidir (Tese 74)

1. Reserva anti-liquidação entra como caso de uso nomeado
   (dimensionamento L/2, top-up contra decay/juros, P\*
   divulgado), ou fica só nas teses?
2. A peça de execução é escrow/keeper com gatilho de LTV,
   DOWN aceito como colateral com haircut (reabre a T68 pelo
   lado do protocolo), ou nenhuma — e aí a promessa não se
   faz?
3. Comparar com put (T15) no mesmo dimensionamento antes de
   qualquer promessa pública?

Decidir junto com a T15, a T39, a T68 e o pacote §10.

## Tese 75 — DOWN como colateral de CDP: mintar dólar contra DOWN (tese radical, 2026-12-13)

Arquivo: `teses-radicais/T75_down-cdp.md`; números de
`simulation/sim_t75_down_cdp.py` (self-checks OK), cenário 88
cruza os mesmos números. Nada aplicado ao contrato.

Colateral de US$ 90.000 em DOWN, dívida em dólar de
US$ 45.000 (LTV 50%), LT de 75%. Num dia o espelho com o CDP
de BTC é exato: liquida a BTC +33,33% (US$ 120.000) contra
−33,33% (US$ 60.000) do CDP de BTC; dívida de US$ 58.500
(LTV 65%) liquida com +13,33% num dia. O caminho quebra o
espelho: rally de +10%/dia liquida em 3,85 dias (BTC +44,31%
acumulado), +2%/dia em 20,07 dias (+48,80%, perto da fronteira
do vault); crash de −10%/dia × 10 leva o colateral a
US$ 233.436,82 (LTV 19,28%). No lateral volátil liquida sem o
BTC sair do lugar — 44,19 dias a ±10%, 169,89 a ±5%, 1.033,53
a ±2% — e juros de 8%/ano + lateral ±2% liquidam em 673 dias.
A cascata tem sinal trocado: liquidar resgata DOWN e compra
BTC para fechar short (US$ 10 mi liquidados ≈ US$ 20 mi de
compra; +2,00% na grade de impacto), realimentação positiva
na alta, quando o vault também está perto da fronteira.
Sobreviver 90 dias de lateral sem top-up limita o LTV inicial
a 60,50% (±5%) ou 32,84% (±10%).

### Recomendação: se listar, haircut por horizonte/orçamento de decay (não pelo LT de um dia), com top-up/amortização e divulgação de liquidação com BTC parado; decidir antes se apoiar a listagem, dado o acoplamento da cascata ao estresse do vault

### O que o responsável pelo projeto precisa decidir (Tese 75)

1. Apoiar listagem do DOWN como colateral de CDP/empréstimo
   com haircut por horizonte publicado, ou desencorajar?
2. O parâmetro divulgado é o orçamento de decay (LTV inicial
   máximo por horizonte/volatilidade) em vez do LT de um dia?
3. Como tratar a cascata de sinal trocado na alta (teto de
   listagem, liquidação parcial, pausa)?

Decidir junto com a T40, T62, T66, T68, T70 e o pacote §10.

## Tese 76 — Short de DOWN: long alavancado que coleta o decay (tese radical, 2026-12-13)

Arquivo: `teses-radicais/T76_short-down.md`; números de
`simulation/sim_t76_short_down.py` (self-checks OK), cenário 89
cruza os mesmos números. Nada aplicado ao contrato.

Capital de US$ 90.000, empréstimo de US$ 45.000 em DOWN, ativo
de US$ 135.000 em BTC: +2x estático (b = 1 dá +3x). Num dia o
payoff é exato (BTC +50% → US$ 180.000; −50% zera o +2x,
−33,33% zera o +3x). No caminho, autodesalavanca na alta
(+10%/dia × 10: US$ 334.464,70 contra US$ 557.256,28 do token
+2x com reset diário; alavancagem efetiva cai a 1,09x) e
liquida na queda (−10%/dia: LT de 75% em 4,04 dias, patrimônio
zero em 5,47 dias; o reset fecha em US$ 9.663,68 sem morrer).
No lateral volátil coleta o decay: +12,03% em 30 dias a
±10%/dia com BTC parado (US$ 100.827,36), enquanto o reset
perde o mesmo que o DOWN perde (US$ 68.345,29). A taxa de
empréstimo de equilíbrio é σ² − 2f (T72): 14,60%/ano a
σ = 2% sem funding, negativa (−2,00 bps/dia) com funding de
+3 bps/dia — mercado de borrow só existe quando a
volatilidade supera o funding. O squeeze é limitado pelo mint
elástico (devolver via mint a 10 bps custa US$ 45 contra
US$ 4.500 de prêmio secundário de 10%), teto que some com o
mint pausado.

### Recomendação: publicar o borrow de equilíbrio σ² − 2f ao lado do sigma de equilíbrio da T72 e avisar que 2x estático não é 2x com reset; apoiar listagem em empréstimo (T75) implica aceitar este short — decidir as duas juntas

### O que o responsável pelo projeto precisa decidir (Tese 76)

1. Publicar a taxa de borrow de equilíbrio σ² − 2f como
   divulgação padrão, junto do sigma de equilíbrio (T72)?
2. O aviso "alavancagem efetiva deriva (1,09x na alta,
   liquidação na queda)" entra no material de listagem?
3. Mint pausado em estresse deve considerar o short
   estrangulado sem o teto de squeeze, ou a pausa é absoluta?

Decidir junto com a T40, T62, T68, T72, T75 e o pacote §10.

## Tese 77 — DCA em DOWN: o aporte periódico não conserta o decay (tese radical, 2026-12-13)

Arquivo: `teses-radicais/T77_dca-down.md`; números de
`simulation/sim_t77_dca_down.py` (self-checks OK), cenário 90
cruza os mesmos números. Nada aplicado ao contrato.

Orçamento de US$ 90.000 em 30 dias: aporte único, 3 aportes ou
30 aportes diários. Na tendência o DCA é só exposição parcial
(idade média do lote 15,5 dias, 51,67% do orçamento exposto em
média): queda de −2%/dia fecha único US$ 163.022,54 contra DCA
US$ 124.138,32; alta de +2%/dia, US$ 49.093,59 contra
US$ 66.813,81. O momento do choque decide: crash de −50% no
dia 1 paga DCA US$ 91.500 contra US$ 135.000 do único; no
dia 30, os dois recebem US$ 135.000 — hedge não se acumula por
calendário (T69). No lateral a fase do calendário manda:
±10% fecha DCA −8,57% numa fase e −16,99% na invertida
(único −24,06% nas duas); a ±2%, +0,39% numa fase e −1,58%
(pior que o único, −1,17%) na outra — é a fase da âncora da
T61 no comprador. Custo médio de US$ 83,06 no lateral ±10%
com preço final de US$ 75,94: comprar mais barato acompanha a
deriva −mu − σ² + 2f (T72), não a vence. Custo fixo de US$ 5
por aporte (grade) é 1,67% num DCA de US$ 9 mil no total.

### Recomendação: se houver material de aportes programados, publicar a tabela honesta (crash cedo, fase, custo fixo) e avisar que DCA atrasa a chegada ao tamanho de Kelly (T73), sem mudar o retorno esperado por lote

### O que o responsável pelo projeto precisa decidir (Tese 77)

1. Material de aportes programados entra, com a tabela
   honesta, ou o produto se apresenta só como posição
   dimensionada (T69/T73)?
2. Frequência sugerida (semanal/mensal) para diluir o custo
   fixo por aporte (T53/T63), ou nenhuma sugestão?
3. O aviso "hedge não se acumula por calendário" entra no
   material de hedge (T39/T69)?

Decidir junto com a T53, T61, T63, T69, T72, T73 e o pacote §10.

## Tese 78 — Regras de saída do detentor: o stop não entrega o rótulo (tese radical, 2026-12-13)

Arquivo: `teses-radicais/T78_regras-de-saida.md`; números de
`simulation/sim_t78_regras_saida.py` (self-checks OK), cenário 91
cruza os mesmos números. Nada aplicado ao contrato.

Posição de US$ 90.000 por 30 dias, regras no fechamento diário,
sem reentrada. Na tendência o stop funciona com overshoot: BTC
+2%/dia fecha segurar US$ 49.093,59; stop de 20% sai no dia 12
com US$ 70.624,51 (−21,53%, não −20%). No gap de +50% num dia,
qualquer stop sai a US$ 45.000, igual a segurar — proteção
contra gap é tamanho (T73) ou put (T15). No lateral o stop é
temporizador de decay: −20% só de decay em 24,32 dias a
±10%/dia (93,50 a ±5%, 568,79 a ±2%), e no caminho construído
dispara no dia 15 pela fase (T61). No V (+2%/dia ×15, −2%/dia
×15) o stop trava US$ 70.624,51 onde segurar fecha
US$ 89.461,51. Take-profit de +50% capa a queda de −2%/dia em
US$ 136.409,97 contra US$ 163.022,54, mas salva no crash com
recuperação (US$ 144.945,90 contra US$ 85.589,10; trailing de
20%: US$ 105.665,56). Como hedge, stop sem reentrada desliga a
proteção: após alta de 12 dias e crash de −50%, patrimônio
US$ 127.695,39 com stop contra US$ 163.007,64 segurando.

### Recomendação: se material sugerir regra de saída, publicar a tabela honesta (gap, overshoot, V, decay) e separar posição especulativa de hedge; tamanho (T73) limita a perda máxima, não o stop

### O que o responsável pelo projeto precisa decidir (Tese 78)

1. Material de regras de saída entra, com a tabela honesta, ou
   o produto se apresenta só com tamanho de posição (T73)?
2. Aviso "stop não protege do dia de +50% e desliga o hedge"
   entra no material de hedge (T39/T69)?
3. Alguma regra de reentrada sugerida, ou nenhuma sugestão?

Decidir junto com a T15, T61, T69, T72, T73 e o pacote §10.

## Tese 79 — LP em AMM: fornecer liquidez ao DOWN é vender o hedge (tese radical, 2026-12-13)

Arquivo: `teses-radicais/T79_lp-amm.md`; números de
`simulation/sim_t79_lp_amm.py` (self-checks OK), cenário 92
cruza os mesmos números. Nada aplicado ao contrato.

Pool de produto constante de US$ 90.000 (50/50) contra segurar
as duas pernas. LP DOWN/USDC é meio DOWN mais short de
volatilidade (valor US$ 90.000·√k): BTC −50% num dia fecha
US$ 110.227,04 contra US$ 112.500,00 do hold (IL −2,02%); BTC
+50% fecha US$ 63.639,61 contra US$ 67.500,00 (IL −5,72%); e o
dia de +100% zera o LP inteiro (US$ 0 contra US$ 45.000,00 do
hold), porque a arbitragem drena o USDC. LP DOWN/BTC destrói
o hedge da T70 nos dois sentidos (valor escala √(1−r²)): BTC
−50% ou +50% fecham os dois US$ 77.942,29 contra US$ 90.000,00
do hold. Lateral de 30 dias a ±10%/dia: LP US$ 78.428,79
contra hold US$ 79.172,64. LVR ≈ σ²/8 ao dia: a σ = 5%/dia,
11,41%/ano do pool, exigindo turnover de 10,42%/dia a taxa de
30 bps (grade) para empatar; no par DOWN/BTC o LVR
quadruplica. Pagar o IL de um dia de +50% com taxas de 30 bps
exige 14,30x o pool em volume (44,66x no DOWN/BTC).

### Recomendação: se houver incentivo a LP, só DOWN/USDC, nunca DOWN/BTC, mostrando o zero no dia de +100% e o turnover de equilíbrio por σ; o custo da liquidez da T62 é este LVR

### O que o responsável pelo projeto precisa decidir (Tese 79)

1. Incentivo a LP entra no desenho, e só no par DOWN/USDC?
2. Material de LP mostra o zero no +100% e o LVR por σ, ou
   liquidez secundária fica sem incentivo e sem promessa?
3. LP concentrado (faixa) é desencorajado no material?

Decidir junto com a T40, T62, T70, T72 e o pacote §10.

## Tese 80 — Staking das taxas: rendimento ou reciclagem? (tese radical, 2026-12-13)

Arquivo: `teses-radicais/T80_staking-taxas.md`; números de
`simulation/sim_t80_staking_taxas.py` (self-checks OK), cenário 93
cruza os mesmos números. Nada aplicado ao contrato.

Distribuir a taxa de mint/resgate (5–10 bps) a quem trava DOWN:
rendimento/dia = taxa × turnover ÷ fração travada. Todos travados
a 10 bps, turnover de 1%/5%/10% ao dia rende 0,37%/1,84%/3,72% ao
ano; pagar o arrasto de variância da T72 exige turnover de
equilíbrio de 40%/dia a σ = 2%/dia (US$ 36.000/dia sobre o NAV de
referência de US$ 90.000, 146x o NAV por ano), 80%/dia a 5 bps,
90%/dia a σ = 3%/dia e 250%/dia a σ = 5%/dia. APY alto é
denominador pequeno: 10% travado mostra 20,02%/ano sobre a mesma
receita, paga pelos 90% não travados. Recuperar o próprio
round-trip leva 40 dias de rendimento a turnover de 5%/dia; um dia
de BTC +50% travado custa 1.732,87 dias de rendimento de
equilíbrio. A receita da taxa a 5%/dia é US$ 4,50/dia — o mesmo
dinheiro que financiaria seguro/keeper.

### Recomendação: nenhum APY de staking sem turnover e fração travada ao lado; a taxa de fluxo compra sobrevivência no fundo de seguro, não marketing

### O que o responsável pelo projeto precisa decidir (Tese 80)

1. Staking das taxas entra no desenho, ou a taxa fica integral
   para seguro/keeper?
2. Se entrar, material mostra turnover, fração travada e a
   cauda travada (1.732,87 dias) ao lado do APY?
3. Trava tem saída de emergência precificada?

Decidir junto com a T22, T30, T53, T65, T72 e o pacote §10.

## Tese 81 — DOWN vs put comprada: o hedge de perda limitada (tese radical, 2026-12-13)

Arquivo: `teses-radicais/T81_down-vs-put.md`; números de
`simulation/sim_t81_down_vs_put.py` (self-checks OK), cenário 94
cruza os mesmos números. Nada aplicado ao contrato.

A escolha do detentor que a T15 (puts como mecanismo do vault)
não precificou: DOWN contra put de BTC de 30 dias ATM sobre o
mesmo nocional de US$ 90.000 (Black-Scholes, r = 0, sem skew,
grades de σ). O prêmio é o preço do teto de perda: US$ 3.931,21
a σ = 2%/dia (4,37% do nocional), US$ 5.893,13 a 3%/dia
(6,55%), US$ 9.802,29 a 5%/dia (10,89%). Crash de um dia de
−50%: a put ganha US$ 39.106,87 líquidos, o DOWN ganha os
US$ 45.000,00 cheios — a diferença é exatamente o prêmio. Alta
de +50% num dia: a put perde só o prêmio, o DOWN perde
US$ 45.000,00 (7,64x o prêmio). Queda em tendência de −2%/dia
por 30 dias: DOWN US$ 163.022,54 contra US$ 40.906,41 de
intrínseco da put — o reset diário compõe e o payoff do DOWN é
exponencial no caminho. Lateral com BTC parado: a put perde o
prêmio; o DOWN perde US$ 21.654,71 a ±10%/dia e US$ 1.053,03 a
±2%/dia. Rolar a put ATM por um ano custa 79,67% do nocional na
grade, contra 28,00%/ano de arrasto do DOWN a σ = 3%/dia (T72,
sem funding); um prêmio equivale a 75,25 dias de decay.

### Recomendação: mostrar a put ao lado do DOWN no material de hedge — quem quer teto de perda é outro cliente; o cliente do DOWN é o payoff composto da tendência ou quem não tem acesso a opções

### O que o responsável pelo projeto precisa decidir (Tese 81)

1. Material de hedge (T39/T69/T74) mostra a comparação com a
   put, com prêmio implícito vs σ² realizado como régua?
2. O posicionamento assume que perda limitada é outro produto,
   ou há série com teto (knock-out) para esse cliente?
3. Cotar prêmio real com skew (M4) antes de publicar a régua
   dos 75,25 dias?

Decidir junto com a T15, T39, T69, T72, T73 e o pacote §10.

## Tese 82 — DOWN vs short perp direto: o mesmo -1x sem o reset (tese radical, 2026-12-13)

Arquivo: `teses-radicais/T82_down-vs-perp.md`; números de
`simulation/sim_t82_down_vs_perp.py` (self-checks OK), cenário 95
cruza os mesmos números. Nada aplicado ao contrato.

A alternativa do detentor que a T81 (put) deixou de fora: short
de BTC direto num perp, mesmo capital e nocional de US$ 90.000.
Um dia é empate exato (crash −50%: os dois US$ 135.000,00; alta
+50%: os dois US$ 45.000,00 com margem cheia) e a ida e volta do
perp é mais barata na grade (taker 4,5 bps/lado US$ 81,00 contra
mint/resgate 10 bps US$ 180,00, 2,22x). O reset compõe nos dois
sentidos: −2%/dia por 30 dias DOWN US$ 163.022,54 contra perp
US$ 130.906,41; +2%/dia DOWN US$ 49.093,59 contra perp
US$ 16.977,46. No lateral com BTC parado o perp não sangra
(US$ 90.000,00 brutos contra DOWN US$ 68.345,29 a ±10%/dia). O
funding de equilíbrio contra o decay é f* = σ²/dia (4,00/9,00/
25,00 bps/dia a σ = 2%/3%/5%/dia) — o dobro do f* do vault na
T72, porque o vault recebe funding sobre o short 2x. Margem
isolada de 20% libera US$ 72.000,00 (80% do capital) mas liquida
no dia 1,91 de uma alta de +10%/dia; margem cheia no dia 7,27; o
DOWN fecha o dia 10 com US$ 31.381,06 e nunca zera na alta
gradual — o risco de margem migra para o short 2x do vault
(fronteira intradiária +50%, cenários 20–22).

### Recomendação: mostrar o perp direto ao lado do DOWN no material de comparação — vender convexidade de tendência e ausência de gestão de margem, não o -1x em si; não prometer eficiência de capital

### O que o responsável pelo projeto precisa decidir (Tese 82)

1. Material de comparação (T39/T69/T81) mostra o perp direto,
   com funding vs σ² como régua?
2. A taxa de 10 bps se defende contra os US$ 81,00 da ida e
   volta taker da grade, ou a ponta de 5 bps vira o padrão?
3. O posicionamento assume o cliente sem acesso a perp/margem
   como público principal?

Decidir junto com a T39, T69, T72, T73, T81 e o pacote §10.

## Tese 83 — DOWN + call comprada: put sintética com convexidade do reset (tese radical, 2026-12-13)

Arquivo: `teses-radicais/T83_down-mais-call.md`; números de
`simulation/sim_t83_down_call.py` (self-checks OK), cenário 96
cruza os mesmos números. Nada aplicado ao contrato.

Combinar o DOWN com uma call ATM comprada (strike
US$ 90.000, 30 dias, prêmio US$ 5.893,13 a σ = 3%/dia, grade
da T81) compra de volta o teto de perda da put: num dia o
payoff é idêntico ao da put por paridade (crash −50%: P&L
US$ 39.106,87 nos dois; alta +50%/+100%: −US$ 5.893,13 nos
dois; acima de +100% o piso zero do NAV quebra a paridade a
favor do combo, +US$ 84.106,87 a BTC +200%). Em 30 dias o
reset separa: tendência −2%/dia P&L US$ 67.129,41 contra
US$ 35.013,28 da put e +2%/dia US$ 26.223,00 contra
−US$ 5.893,13 — longo de tendência nos dois sentidos. No
lateral paga prêmio e decay: −US$ 27.547,85 a ±10%/dia e
−US$ 6.946,16 a ±2%/dia, contra −US$ 5.893,13 da put. O
preço é o capital: US$ 95.893,13 comprometidos (106,55% do
nocional, 16,27x o prêmio da put) e rolagem da call de
US$ 70.717,57/ano (78,58% do nocional) na grade.

### Recomendação: mostrar o combo como posição longa de tendência com teto de um dia — nunca como "DOWN com seguro"; o capital de 106,55% do nocional vai escrito ao lado

### O que o responsável pelo projeto precisa decidir (Tese 83)

1. Material de comparação (T39/T69/T81/T82) mostra o combo
   com capital e perda lateral (4,67x o prêmio a ±10%/dia)
   publicados?
2. Se houver série com teto (T81), o custo de montar o teto
   por fora (prêmio + decay + capital travado) é a régua do
   preço dela?
3. Cotar call real com skew (M4) antes de usar a paridade
   como régua?

Decidir junto com a T15, T39, T69, T72, T73, T81, T82 e o
pacote §10.

## Tese 84 — Collar sobre o DOWN: o teto "grátis" entrega o crash (tese radical, 2026-12-13)

Arquivo: `teses-radicais/T84_collar-down.md`; números de
`simulation/sim_t84_collar.py` (self-checks OK), cenário 97
cruza os mesmos números. Nada aplicado ao contrato.

Vender uma put para financiar a call da T83 (prêmio
US$ 5.893,13, σ = 3%/dia, 30 dias): a put −10% (strike
US$ 81.000) paga US$ 2.207,71, só 37,46% do prêmio; a −20%
paga US$ 530,40 (9,00%). Custo zero exige vender a put ATM,
e aí o payoff de um dia é identicamente zero (crash −50% e
alta +50%: P&L US$ 0,00 nos dois) — o teto grátis entrega o
crash. O que sobra em 30 dias é só a convexidade do reset:
tendência ±2%/dia rende US$ 32.116,13 nos dois sentidos e o
lateral ±10%/dia perde US$ 21.654,71 (decay puro). O collar
parcial a 81.000 (prêmio líquido US$ 3.685,42) capa o crash
de um dia em US$ 5.314,58 contra US$ 39.106,87 do combo da
T83, e a margem cash-secured da put vendida leva o capital
a US$ 174.685,42 (194,09% do nocional).

### Recomendação: fechar a família de opções com esta régua — o teto não se autofinancia; série com teto (T81) cobra prêmio explícito, nunca "custo zero"

### O que o responsável pelo projeto precisa decidir (Tese 84)

1. Material de comparação (T81/T82/T83) mostra o collar
   como tendência sem direção pagando decay, não como
   hedge?
2. Se houver série com teto, fica registrado que o preço
   vem de prêmio explícito e não da cauda de queda vendida?
3. Cotar put real com skew de queda (M4) antes de usar os
   37,46% como régua, já que o skew melhora o financiamento?

Decidir junto com a T15, T39, T69, T72, T73, T81, T82, T83 e
o pacote §10.

## Tese 85 — DOWN + straddle comprado: volatilidade de um lado só (tese radical, 2026-12-13)

Arquivo: `teses-radicais/T85_down-mais-straddle.md`; números
de `simulation/sim_t85_down_straddle.py` (self-checks OK),
cenário 98 cruza os mesmos números. Nada aplicado ao
contrato.

Comprar call e put ATM junto com o DOWN (straddle prêmio
US$ 11.786,26, σ = 3%/dia, 30 dias, grade da T81) não
compra volatilidade simétrica: num dia, por paridade, o
combo é exatamente 2 puts (crash −50%: P&L US$ 78.213,74
nos dois; alta +50%: −US$ 11.786,26 nos dois, onde o
straddle sozinho ganharia US$ 33.213,74) — o DOWN mata o
lado de alta e dobra o de queda, e o equilíbrio de alta só
vem acima de +113,10% (piso zero do NAV; a +200% num dia,
+US$ 78.213,74). Em 30 dias o reset separa das 2 puts pela
convexidade da T84: tendência ±2%/dia soma US$ 32.116,13
(−2%/dia: US$ 102.142,69 contra US$ 70.026,56; +2%/dia:
US$ 20.329,87 contra −US$ 11.786,26) e o lateral ±10%/dia
subtrai o decay (−US$ 33.440,98 contra −US$ 11.786,26).
Capital comprometido US$ 101.786,26 (113,10% do nocional,
8,64x o prêmio do straddle sozinho) e rolagem de
US$ 141.435,14/ano (157,15% do nocional) na grade.

### Recomendação: fechar a família de opções com esta régua — volatilidade simétrica se compra sem o DOWN; série "volatilidade" sobre o DOWN nasce direcional e o nome teria de dizer isso

### O que o responsável pelo projeto precisa decidir (Tese 85)

1. Material de comparação (T81/T82/T83/T84) mostra o combo
   como 2 puts com capital de 113,10%, não como
   volatilidade comprada?
2. Se houver série de volatilidade, fica registrado que
   com DOWN dentro ela é direcional (equilíbrio −6,55% na
   queda contra +113,10% na alta)?
3. Cotar straddle real com skew (M4) antes de usar a
   paridade como régua?

Decidir junto com a T15, T39, T69, T72, T73, T81, T82,
T83, T84 e o pacote §10.

## Tese 86 — DOWN + strangle comprado: o desconto vira zona morta (tese radical, 2026-12-13)

Arquivo: `teses-radicais/T86_down-mais-strangle.md`; números
de `simulation/sim_t86_down_strangle.py` (self-checks OK),
cenário 99 cruza os mesmos números. Nada aplicado ao
contrato.

A versão barata da T85: strangle com strikes ±10% (call
US$ 99.000 a US$ 2.697,25, put US$ 81.000 a US$ 2.207,71),
prêmio US$ 4.904,97, 58,38% mais barato que o straddle. O
desconto cria uma zona morta: entre +10% e +100% num dia o
combo perde US$ 13.904,97 constantes — mais que os
US$ 11.786,26 da T85 — e o equilíbrio piora nos dois lados
(−7,72% na queda contra −6,55%; +115,45% na alta contra
+113,10%; crash −50%: US$ 76.095,03 contra US$ 78.213,74).
Onde as opções expiram sem valor, a economia de prêmio de
US$ 6.881,30 aparece inteira (lateral ±10%/dia:
−US$ 26.559,68 contra −US$ 33.440,98); em tendência de
30 dias o combo fica US$ 2.118,70 atrás da T85 nos dois
sentidos. Capital comprometido US$ 94.904,97 (105,45% do
nocional) e rolagem de US$ 58.859,59/ano (65,40% do
nocional) na grade.

### Recomendação: mostrar o desconto como aposta de lateral mais barata, não volatilidade mais barata — afastar strike troca custo de rolagem por buraco de payoff, e o nome direcional da T85 continua valendo

### O que o responsável pelo projeto precisa decidir (Tese 86)

1. Material de comparação (T81/T83/T84/T85) mostra a zona
   morta +10% a +100% (−US$ 13.904,97) ao lado da economia
   de prêmio?
2. Série "volatilidade" sobre o DOWN, se houver, fica
   registrada como direcional também na versão ±10%?
3. Cotar strangle real com skew (M4) antes de usar a
   grade como régua?

Decidir junto com a T15, T39, T69, T72, T73, T81, T82,
T83, T84, T85 e o pacote §10.

## Tese 87 — DOWN + strangle vendido: financiar o decay vende o crash (tese radical, 2026-12-13)

Arquivo: `teses-radicais/T87_down-mais-strangle-vendido.md`;
números de `simulation/sim_t87_down_strangle_vendido.py`
(self-checks OK), cenário 100 cruza os mesmos números.
Nada aplicado ao contrato.

O espelho da T86: vender o strangle ±10% (call
US$ 99.000, put US$ 81.000), receber US$ 4.904,97 de
prêmio e financiar o decay do DOWN. No lateral calmo
paga (±2%/dia: prêmio 4,66x o decay de US$ 1.053,03,
combo +US$ 3.851,94); no lateral violento cobre só
22,65% do decay (±10%/dia: −US$ 16.749,75 contra
−US$ 21.654,71). O crash vira teto: qualquer queda de um
dia além de −10% rende os mesmos US$ 13.904,97 (crash
−50%: contra +US$ 45.000,00 do DOWN sozinho) e a alta
perde o piso (+50% num dia: −US$ 76.095,03, patrimônio
restante US$ 9.000,00; patrimônio zero a +55%; +100%:
−US$ 166.095,03; tendência +2%/dia: −US$ 100.023,99).
Equilíbrio a +5,45% de alta num dia, ganho máximo
US$ 13.904,97, perda ilimitada; prêmio anualizado bruto
65,40% do nocional antes de payoffs; capital líquido
94,55% do nocional. Identidade: T87 + T86 = 2x o P&L do
DOWN sozinho — vender volatilidade redistribui o retorno
do token entre teto e cauda, não cria renda.

### Recomendação: não mostrar venda de volatilidade como renda sobre o DOWN — ela capa o crash em 15,45% do nocional e descapa a perda de alta; material honesto mostra o teto e o patrimônio zero a +55% ao lado do prêmio

### O que o responsável pelo projeto precisa decidir (Tese 87)

1. Material de comparação (T81/T83/T84/T85/T86) mostra o
   espelho vendido com teto de US$ 13.904,97 e cauda
   ilimitada?
2. Alguma série futura pode embutir venda de opções, ou
   fica registrado que isso vende o próprio produto?
3. Cotar strangle real com skew e margem (M4) antes de
   usar a grade como régua?

Decidir junto com a T15, T39, T69, T72, T73, T81, T82,
T83, T84, T85, T86 e o pacote §10.

## Tese 88 — DOWN + iron condor: risco definido devolve o crash, mas não o piso (tese radical, 2026-12-13)

Arquivo: `teses-radicais/T88_iron-condor-down.md`;
números de `simulation/sim_t88_iron_condor.py`
(self-checks OK), cenário 101 cruza os mesmos números.
Nada aplicado ao contrato.

A correção clássica da T87: comprar as asas ±20% (put
US$ 72.000, call US$ 108.000) sobre o strangle vendido
±10%. As asas custam US$ 1.618,74 (33,00% do prêmio
vendido); prêmio líquido US$ 3.286,23, capital líquido
US$ 86.713,77 (96,35% do nocional). Fora das asas o combo
é o DOWN sozinho menos US$ 5.713,77 (largura do spread
US$ 9.000,00 menos o prêmio líquido): crash de −50% num
dia +US$ 39.286,23 contra +US$ 45.000,00 do DOWN sozinho
e +US$ 13.904,97 da T87, com platô de US$ 12.286,23 entre
−10% e −20%; tendência de queda +US$ 67.308,77 contra
+US$ 73.022,54. A alta ganha teto mas não piso: +50%
−US$ 50.713,77, +100%/+200% −US$ 95.713,77 — mais que o
capital líquido, patrimônio de −US$ 9.000,00 (a largura do
spread), porque o DOWN zera e o spread ainda deve
US$ 9.000,00; tendência de alta −US$ 46.620,18 contra
−US$ 40.906,41. O financiamento do decay encolhe: BTC
parado +US$ 3.286,23, equilíbrio +3,65%, lateral ±2%/dia
3,12x o decay (combo +US$ 2.233,20), lateral ±10%/dia só
15,18% (combo −US$ 18.368,49, pior que os
−US$ 16.749,75 da T87 — no lateral violento as asas são
custo puro). Prêmio líquido anualizado bruto 43,82% do
nocional antes de payoffs.

### Recomendação: se venda de volatilidade aparecer em material, que seja nesta forma — prêmio líquido, desconto de US$ 5.713,77 fora das asas e patrimônio de −US$ 9.000,00 na alta extrema ao lado do anualizado; registrar que risco definido nas opções não restaura o piso zero do DOWN sem margem extra

### O que o responsável pelo projeto precisa decidir (Tese 88)

1. Material de comparação mostra o iron condor como a
   forma honesta de vender volatilidade, com o desconto e
   o patrimônio negativo declarados?
2. A aposta binária no vencimento dentro de ±10% tem
   algum papel de produto, ou fica registrada como
   estrutura do detentor, fora do token?
3. Cotar condor real com skew, spreads das asas e margem
   (M4) antes de usar a grade como régua?

Decidir junto com a T15, T39, T69, T72, T73, T81, T82,
T83, T84, T85, T86, T87 e o pacote §10.

## Tese 89 — DOWN + asas assimétricas: a asa barata devolve o crash, a cara não devolve o piso (tese radical, 2026-12-13)

Arquivo: `teses-radicais/T89_asas-assimetricas.md`;
números de `simulation/sim_t89_asas_assimetricas.py`
(self-checks OK), cenário 102 cruza os mesmos números.
Nada aplicado ao contrato.

Comprar só uma asa do condor da T88. As asas não custam o
mesmo (put US$ 72.000 por US$ 530,40; call US$ 108.000
por US$ 1.088,34, 2,05x — ±20% aritmético não é
simétrico em log) nem entregam o mesmo. Só a asa put:
prêmio líquido US$ 4.374,57 (4,86% do nocional,
anualizado bruto 58,33% antes de payoffs), crash de −50%
num dia +US$ 40.374,57 — melhor que os +US$ 39.286,23 da
T88, desconto de US$ 4.625,43 sobre o DOWN sozinho —,
tendência de queda +US$ 68.397,11, equilíbrio +4,86%,
financiamento do decay de volta a 20,20% no lateral
±10%/dia (combo −US$ 17.280,15) e 4,15x no ±2%/dia
(+US$ 3.321,54). O preço é a call vendida nua: +50% num
dia −US$ 76.625,43, patrimônio zero a +55%, +100%
−US$ 166.625,43, tendência de alta −US$ 100.554,39. Só a
asa call é o pior dos dois mundos: prêmio líquido
US$ 3.816,62, crash continua capado em +US$ 12.816,62
(menos que a T87 sem asa) e a alta extrema ainda deixa
patrimônio de −US$ 9.000,00 — a asa cara compra teto,
não piso. Sensibilidade: asa put log-simétrica
(US$ 75.000) custa US$ 906,95, prêmio líquido
US$ 3.998,01, mas a largura menor melhora o crash para
+US$ 42.998,01; parte da vantagem é convenção de strike,
e o skew real de queda corrói o resto.

### Recomendação: comparação de venda de volatilidade declara qual cauda está segurada e qual está nua, com patrimônio na alta extrema ao lado do prêmio; strikes em distância log ou declarados como aritméticos

### O que o responsável pelo projeto precisa decidir (Tese 89)

1. Material mostra a assimetria das asas (crash segurado
   barato, piso não restaurado pela asa cara) ou só o
   condor inteiro da T88?
2. Call vendida nua sobre DOWN é estrutura registrável
   do detentor ou fora de qualquer material, pelo risco
   sem teto?
3. Cotar asas reais com skew e spreads (M4) antes de
   usar a assimetria da grade como régua?

Decidir junto com a T15, T39, T69, T72, T73, T81, T82,
T83, T84, T85, T86, T87, T88 e o pacote §10.


## Tese 90 — Frequência do reset: o relógio decide o produto (tese radical, 2026-12-13)

Arquivo: `teses-radicais/T90_frequencia-reset.md`;
números de `simulation/sim_t90_frequencia_reset.py`
(self-checks OK), cenário 103 cruza os mesmos números.
Nada aplicado ao contrato.

Mesmo caminho de preço, três relógios. Variância
intradiária: ida e volta de +10% todo dia por 30 dias deixa
o reset diário em US$ 90.000,00 (não vê nada) e o de 12h em
US$ 51.900,87 (−42,33%); +2% e retorno: US$ 87.906,26 contra
parado. Tendência suave compõe ao contrário: −2%/dia 12h
US$ 163.994,00 contra US$ 163.022,54 do diário e
US$ 153.568,39 do semanal; +2%/dia US$ 49.392,07 contra
US$ 49.093,59 e US$ 45.362,04 — o semanal é o pior nos dois
sentidos, e o limite contínuo (US$ 164.990,99 /
US$ 49.686,38) é o inverso puro do preço. A fronteira é por
intervalo: alta suave de +60% num dia deixa o horário em
US$ 55.724,37 onde o diário liquida (C1 +50%); +100% suave,
horário US$ 44.081,79 contra zero — mas gap único de +50%
liquida qualquer frequência e +100% zera todas. Custo de
execução cresce com √frequência: horário maker 0,0070% do
NAV/dia (2,54%/ano), diário 0,0014% (0,52%/ano), razão
4,90x; 8.760 resets/ano contra 365.

### Recomendação: comparação de frequência declara variância intradiária, composição e fronteira por intervalo juntas; fronteira enunciada por intervalo, com o gap como caso sem solução por frequência

### O que o responsável pelo projeto precisa decidir (Tese 90)

1. O reset diário continua como ponto de partida declarado
   (não ótimo demonstrado), ou a frequência vira parâmetro
   de produto a medir com série real (M9)?
2. O desconto de composição do lote semanal do §10
   (94,20% / 92,40% do diário nas tendências medidas) entra
   na conta do pacote ao lado do custo operacional?
3. Material enuncia a fronteira por intervalo entre resets,
   com o gap de +50% como liquidação de qualquer frequência?

Decidir junto com a T17, T26, T35, T61 e o pacote §10.

## Tese 91 — Reset parcial (λ): suavizar o rebalanceamento troca o −1x por beta defasado (tese radical, 2026-12-13)

Arquivo: `teses-radicais/T91_reset-parcial.md`;
números de `simulation/sim_t91_reset_parcial.py`
(self-checks OK), cenário 104 cruza os mesmos números.
Nada aplicado ao contrato.

Cada reset move só uma fração λ do gap de delta até o alvo
−1x (λ=1 é o desenho base; λ=0 nunca rebalanceia). Lateral
ida e volta (+10%, −9,09%) por 30 dias: λ=1 termina em
US$ 68.345,29 (−24,06%), λ=0,5 em US$ 81.807,09 (−9,10%),
λ=0 parado em US$ 90.000,00 — o decay é o reset. Tendência
devolve a composição nos dois sentidos: −2%/dia λ=0,5
US$ 159.722,92 contra US$ 163.022,54 do λ=1; +2%/dia
US$ 47.891,89 contra US$ 49.093,59. E o beta deixa de ser
−1x: em λ=0,5, 1,1111 após dia de +10%, 0,9091 após −10%,
2,0000 após +50%, 0,6667 após −50% — aposta em reversão à
média embutida no hedge. A fronteira troca de lado: crash
−50% + recuperação +100% zera o λ=1 e deixa λ=0,5 em
US$ 45.000,00, mas alta suave de +10%/dia mata λ=0 no dia
8 e λ=0,25 no dia 12 (λ=0,5 fecha 30 dias em US$ 1.216,11
contra US$ 3.815,20); gap único de +100% zera qualquer λ.
Giro não cai com λ na tendência (o gap acumula): λ=0,5
gira 91,43% do λ=1 na queda e 100,39% na alta, contra
36,79% no lateral.

### Recomendação: λ é parâmetro de produto, não desconto de execução — qualquer λ<1 declara o beta defasado e a aposta em reversão, e economia de giro só é alegada no lateral

### O que o responsável pelo projeto precisa decidir (Tese 91)

1. O reset cheio (λ=1) continua sendo a definição do
   produto, ou λ vira parâmetro a medir com série real
   (M9), aceitando que o rótulo −1x só vale em λ=1?
2. Se alguma variante usar λ<1, o material declara o beta
   defasado (1,1111/0,9091 após ±10% em λ=0,5) e a morte
   mais cedo na alta suave, ao lado do decay menor?
3. λ dependente de estado (maior perto da fronteira,
   família T7/T26) merece medição própria ou fica fora?

Decidir junto com a T26, T36, T90 e o pacote §10.

## Tese 92 — λ assimétrico: a catraca de segurança fica com as duas fronteiras boas e vende o crash (tese radical, 2026-12-13)

Arquivo: `teses-radicais/T92_lambda-assimetrico.md`;
números de `simulation/sim_t92_lambda_assimetrico.py`
(self-checks OK), cenário 105 cruza os mesmos números.
Nada aplicado ao contrato.

λ dependente de estado, a ressalva aberta da T91. A
catraca de segurança (λ=1 após dia de alta, λ=0,5 após
dia de queda) fica com as duas fronteiras boas: alta
suave de +10%/dia por 30 dias termina em US$ 3.815,20,
exatamente o λ=1, e crash de −50% + recuperação de
+100% termina em US$ 45.000,00 como o λ=0,5, onde o λ=1
zerava; lateral no meio, US$ 77.758,34 (−13,60%), giro
de 55,03% do cheio; beta após +10% volta a 1,0000 e o
defasado só resta do lado da queda (0,9091 após −10%).
O preço é a composição da queda: −10%/dia por 30 dias
paga US$ 1.074.988,28 contra US$ 1.570.446,20 do λ=1.
A catraca inversa está dominada (crash+recuperação
zera, alta suave rende como o λ=0,5). O gatilho de beta
≥1,25 é gatilho de retorno disfarçado ((1+r)/(1−r),
limiar r ≥ +11,11%): nunca dispara no lateral ±10%
(US$ 81.807,09, o λ=0,5 puro) e quase iguala o λ=1 na
alta suave (US$ 3.166,59) — nos caminhos à mão, compra
quase toda a proteção sem o decay extra.

### Recomendação: se alguma variante usar λ<1, a forma defensável é assimétrica para o lado da alta, declarando o beta defasado só na queda e o payoff de crash reduzido; λ fixo e λ inverso estão dominados nos caminhos medidos

### O que o responsável pelo projeto precisa decidir (Tese 92)

1. A catraca (ou o gatilho de beta) entra no desenho de
   alguma variante, aceitando vender a composição do
   crash sustentado, ou o reset cheio segue como
   definição?
2. Se entrar, o material declara o beta defasado só do
   lado da queda e o payoff de crash reduzido ao lado
   do decay menor?
3. O limiar do gatilho é calibrado com série real (M9)
   antes de qualquer uso, dado que em retornos mistos
   ele deixa de ser limpo?

Decidir junto com a T26, T36, T90, T91 e o pacote §10.

## Tese 93 — λ assimétrico sob retornos mistos: o drama evapora, sobra o giro (tese radical, 2026-12-13)

Arquivo: `teses-radicais/T93_lambda-misto.md`;
números de `simulation/sim_t93_lambda_misto.py`
(self-checks OK, semente fixa 93), cenário 106 cruza os
mesmos números. Nada aplicado ao contrato.

As regras da T92 sobre 2.000 caminhos sintéticos de
90 dias por regime (neutro, alta, queda, vol alta).
No NAV, quase nada: as medianas diferem por menos de
~1,3% entre regras em todos os regimes (neutro:
λ=1 US$ 85.302,57, λ=0,5 US$ 85.304,41, catraca
US$ 85.310,79; vol alta é a maior distância, catraca
US$ 73.737,46 contra US$ 72.767,49). O desconto de
decay do lateral perfeito era propriedade do caminho,
não da regra. A catraca é aposta de regime: vence o
λ=1 em 63,40% dos caminhos no neutro, 79,10% na alta
e 68,75% na vol alta, mas só 41,85% na queda — vende
o cenário em que o DOWN mais deveria pagar. O gatilho
de beta ≥1,25 quase nunca dispara sob mistura (0,42%
dos dias no neutro) e fica colado no λ=0,5; a
"proteção quase grátis" da T92 era artefato do caminho
limpo. O limiar 1,10 dispara em 8,45% dos dias e fica
entre a catraca e o λ=0,5; 1,50 é o λ=0,5 com outro
nome. O que sobra é giro (λ=0,5: 57,16% do cheio;
catraca: 74,63%), que em grade maker economiza só
US$ 28,24 e US$ 16,73 por 90 dias sobre US$ 90.000.

### Recomendação: λ parcial não é melhoria de NAV; se entrar em alguma variante, a justificativa honesta é custo de execução e sobrevivência às fronteiras, declarando que a catraca perde no regime de queda; gatilho de beta, se houver, com limiar perto de 1,10

### O que o responsável pelo projeto precisa decidir (Tese 93)

1. A catraca/gatilho segue em consideração sabendo que,
   sob retornos mistos, o ganho de mediana é ~zero e a
   catraca perde justamente no regime de queda?
2. Se seguir, a justificativa registrada é custo de
   execução (giro) e fronteiras da T91/T92, não NAV?
3. O limiar do gatilho é recalibrado para ~1,10 e
   validado em série real (M9) antes de qualquer uso?

Decidir junto com a T26, T36, T90, T91, T92 e o
pacote §10.


## Tese 94 — λ sob autocorrelação: o sinal decide, o ótimo é de canto (tese radical, 2026-12-13)

Arquivo: `teses-radicais/T94_lambda-autocorrelacao.md`;
números de `simulation/sim_t94_lambda_autocorrelacao.py`
(self-checks OK, semente fixa 94), cenário 107 cruza os
mesmos números. Nada aplicado ao contrato.

λ ∈ {0; 0,25; 0,5; 0,75; 1} e a catraca da T92 sobre
2.000 caminhos sintéticos AR(1) de 90 dias por regime
(σ 3,5%/dia, 7% nos extremos; φ ∈ {−0,4; −0,2; 0;
+0,2; +0,4}). A φ=0 as medianas quase coincidem
(λ=1 US$ 86.099,88, catraca US$ 86.377,25), replicando
a T93. A φ=−0,4 a mediana cai monotonicamente com λ
(0,25: US$ 90.446,44, +5,43% sobre o λ=1 de
US$ 85.785,77, vencendo em 99,60% dos caminhos; catraca
99,85%; a σ=7% o λ=0,25 fica +24,90%). A φ=+0,4 o sinal
inverte: λ=1 é o melhor (US$ 86.553,79), λ=0,5 vence em
0,05% dos caminhos e a catraca em 2,95% (a σ=7% o
λ=0,5 fica −20,64%). Não há λ interior ótimo: o canto
troca com o sinal de φ, e a mediana alta do λ=0 esconde
10,85%–33,15% de caminhos zerados.

### Recomendação: λ parcial é aposta de autocorrelação — só entra em variante com φ negativo medido em série real (M9) e rótulo declarado; sem essa medição, o reset cheio segue como definição do −1x

### O que o responsável pelo projeto precisa decidir (Tese 94)

1. A medição do φ real (janela, estabilidade, σ) entra
   no M9 como pré-requisito de qualquer λ<1?
2. Se φ medido for ≥0 ou instável, λ parcial/catraca
   saem de consideração e o reset cheio fecha a questão?
3. Se φ for negativo e estável, qual canto (λ baixo ou
   catraca) e com que rótulo de aposta no material?

Decidir junto com a T26, T36, T90, T91, T92, T93 e o
pacote §10.

## Tese 95 — λ adaptativo: estimar φ funciona, a troca de regime cobra o atraso (tese radical, 2026-12-13)

Arquivo: `teses-radicais/T95_lambda-adaptativo.md`;
números de `simulation/sim_t95_lambda_adaptativo.py`
(self-checks OK, semente fixa 95), cenário 108 cruza os
mesmos números. Nada aplicado ao contrato.

Regra adaptativa (φ̂ lag-1 de janela 30/60/90 dias;
φ̂ < 0 → λ = 0,25, senão λ = 1; variante com limiar
−0,15) contra λ = 1, λ = 0,25 fixo, catraca e oráculo,
em 2.000 caminhos AR(1) de 90 dias por regime
(σ 3,5%/dia, histórico prévio de 90 dias). Com φ fixo
em ±0,4 a janela 60 empata com o oráculo na mediana
(φ = −0,4: US$ 89.225,80, +5,55% sobre o λ = 1;
φ = +0,4: US$ 83.891,02, igual ao λ = 1) — estimar o
sinal é fácil quando |φ| é grande. A φ = 0 a regra de
sinal puro fica em λ = 0,25 em 58,89% dos dias por
viés negativo do estimador (~−1/(W−1)); o limiar
−0,15 corta o falso positivo para 3,33% dos dias. Na
troca de sinal no dia 45 o atraso decide: de −0,4
para +0,4 a janela 30 captura 65,4% do ganho do
oráculo (+2,53% sobre o λ = 1), a janela 60 captura
~0% e a 90 fica abaixo do λ = 1; no sentido contrário
a janela 30 captura 70,6%, a 60 captura 56,0% e a 90,
24,3%. Janela longa "robusta" entrega o ganho na troca
para momentum, o sentido em que λ baixo sangra.

### Recomendação: λ adaptativo só com janela curta (~30 dias), limiar negativo declarado e M9 medindo nível de φ, taxa de troca de sinal e comportamento perto de φ = 0; sem isso, reset cheio

### O que o responsável pelo projeto precisa decidir (Tese 95)

1. O M9 mede também a estabilidade/taxa de troca de
   sinal de φ, e não só o nível médio?
2. Se λ adaptativo entrar em variante, janela curta e
   limiar negativo são obrigatórios no desenho, com o
   rótulo de que entre trocas o produto pode estar no
   canto errado por semanas?
3. Se o φ real for pequeno (|φ| ≲ 0,1), λ adaptativo
   sai de consideração junto com o λ parcial fixo?

Decidir junto com a T26, T36, T90, T91, T92, T93, T94 e
o pacote §10.

## Tese 96 — λ contínuo: dose honesta, captura diluída (tese radical, 2026-12-13)

Arquivo: `teses-radicais/T96_lambda-continuo.md`;
números de `simulation/sim_t96_lambda_continuo.py`
(self-checks OK, semente fixa 96), cenário 109 cruza os
mesmos números. Nada aplicado ao contrato.

λ = clip(1 + k·φ̂, 0,25, 1) (k = 1,875/0,9375, janela
30/60, variante EWMA) contra λ = 1, binário da T95 e
oráculo, em 2.000 caminhos AR(1) de 90 dias por regime
(σ 3,5%/dia, histórico prévio de 90 dias; φ fixo em
−0,4/−0,1/0/+0,1/+0,4 e troca de sinal no dia 45).
Com φ negativo o contínuo nunca chega ao canto: a
φ = −0,4 captura 86,3% do ganho do oráculo
(US$ 89.310,91, λ médio 0,37) contra 99,5% do binário,
e a φ = −0,1 só 33,9% (US$ 86.132,78) contra 76,5% —
o binário sobrevive ao φ pequeno, contra a ressalva
da T95. Com φ ≥ 0 o contínuo conserta a dose: λ médio
0,85 a φ = 0 e 0,93 a φ = +0,1, contra 0,57/0,72 do
binário no canto por viés do estimador. Nas trocas
cada um ganha um sentido (contínuo 62,4% contra 53,5%
na troca para momentum; binário 76,0% contra 62,7% na
contrária); suavizar o λ por EWMA é atraso puro
(18,3%/40,0%), dominado.

### Recomendação: binário × contínuo é escolha de qual erro declarar (dose cheia com falso positivo no canto × dose proporcional que nunca paga o prêmio inteiro); M9 nos dois casos, EWMA arquivado

### O que o responsável pelo projeto precisa decidir (Tese 96)

1. Se λ adaptativo entrar em variante, o produto
   declara dose cheia (binário) ou dose proporcional
   (contínuo), sabendo que o contínuo devolve
   13–43 pontos da captura onde φ é negativo?
2. Um mapa não-linear (rampa curta abaixo de
   φ̂ = −0,15) merece teste antes de fechar a forma,
   ou a família fecha aqui?
3. O M9 mede φ com resolução para distinguir
   |φ| ≈ 0,1, onde o binário ainda captura 76,5%?

Decidir junto com a T26, T36, T90, T91, T92, T93, T94,
T95 e o pacote §10.

## Tese 97 — λ com rampa curta: captura de volta, dose no meio (tese radical, 2026-12-13)

Arquivo: `teses-radicais/T97_lambda-rampa.md`;
números de `simulation/sim_t97_lambda_rampa.py`
(self-checks OK, semente fixa 97), cenário 110 cruza os
mesmos números. Nada aplicado ao contrato.

Rampas de largura 0,10/0,15/0,20 (canto 0,25 em
φ̂ ≤ −largura, 1 em φ̂ ≥ 0, janela 30) e degrau puro
em −0,15, contra λ = 1, binário da T95, contínuo da
T96 e oráculo, em 2.000 caminhos AR(1) de 90 dias por
regime (σ 3,5%/dia, histórico prévio de 90 dias; φ
fixo em −0,4/−0,1/0/+0,1/+0,4 e troca de sinal no dia
45). A rampa 0,10 recupera a captura: 97,5% a
φ = −0,4 (US$ 90.548,04) e 63,7% a φ = −0,1, contra
99,1%/69,8% do binário e 78,7%/33,4% do contínuo
linear; largura maior dilui monotonicamente. Onde
φ ≥ 0 a dose fica no meio (λ médio 0,65 a φ = 0 e
0,79 a φ = +0,1, entre binário 0,55/0,72 e contínuo
0,84/0,93). Nas trocas é a mais equilibrada
(66,8%/66,0%, sem sentido fraco); o degrau −0,15 tem
a melhor dose (0,82/0,94) e a melhor saída para
momentum (81,5%), mas captura só 32,1% a φ = −0,1.

### Recomendação: se λ adaptativo entrar, rampa de largura 0,10 é o compromisso mais defensável da família (perto do binário em captura, dose melhor, trocas equilibradas) — mas é andar sobre a fronteira da T96, não quebrá-la; M9 continua prévio

### O que o responsável pelo projeto precisa decidir (Tese 97)

1. A família λ adaptativo fecha na rampa 0,10 como
   forma de referência para o M9 testar, ou segue
   varrendo larguras/janelas em sintético?
2. O M9 mede φ com resolução para distinguir
   |φ| ≈ 0,1, onde rampa e binário ainda capturam
   63,7%/69,8% e o degrau desaba para 32,1%?

Decidir junto com a T26, T36, T90, T91, T92, T93, T94,
T95, T96 e o pacote §10.

## Tese 98 — Rampa fina e janela 60: a janela decide, a largura não (tese radical, 2026-12-13)

Arquivo: `teses-radicais/T98_rampa-fina-janela60.md`;
números de `simulation/sim_t98_rampa_janela.py`
(self-checks OK, semente fixa 98), cenário 111 cruza os
mesmos números. Nada aplicado ao contrato.

Fecha as duas ressalvas da T97: larguras finas
0,05/0,075 (janela 30) e rampa 0,10/0,15 com janela
60, contra λ = 1, binário janela 30/60 e oráculo, em
2.000 caminhos AR(1) de 90 dias por regime (σ
3,5%/dia, histórico prévio de 90 dias; φ fixo em
−0,4/−0,1/0/+0,1/+0,4 e troca de sinal no dia 45).
Largura fina compra ~1 ponto de captura a φ = −0,4
(96,1% a 0,05 contra 94,9% a 0,10; binário 97,2%) e
nada claro a φ = −0,1 (68,4%/71,0%/69,6%), cobrando
dose onde φ ≥ 0 (λ mediano a φ = 0: 0,60/0,63/0,65;
a φ = +0,1: 0,77/0,79/0,81). Janela 60 com φ estável
domina (rampa 0,10 captura 100,0% a φ = −0,4, λ
mediano 0,94 a φ = +0,1; binário janela 60 captura
87,2% a φ = −0,1), mas na troca de regime colapsa:
−2,3%/32,6% de captura contra 46,5%/68,7% da janela
30. Janela é aposta sobre a taxa de troca de regime.

### Recomendação: largura 0,10 fecha como compromisso; janela 30 é o padrão prudente até o M9 medir nível de φ e taxa de troca — janela 60 só com regime demonstradamente duradouro

### O que o responsável pelo projeto precisa decidir (Tese 98)

1. O M9 mede também a taxa de troca de sinal de φ,
   sem a qual janela 30 vs 60 é chute?
2. A família λ adaptativo fecha aqui (rampa 0,10,
   janela 30) como forma de referência para o M9?

Decidir junto com a T26, T36, T90, T91, T92, T93, T94,
T95, T96, T97 e o pacote §10.

## Tese 99 — Janela dupla: discordância de sinal como alarme de troca (tese radical, 2026-12-13)

Arquivo: `teses-radicais/T99_janela-dupla.md`;
números de `simulation/sim_t99_janela_dupla.py`
(self-checks OK, semente fixa 99), cenário 112 cruza os
mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T98 (troca única no dia 45, taxas
intermediárias não medidas): janela dupla (rampa 0,10
sobre φ̂60, cai para φ̂30 quando os sinais discordam)
e trocas periódicas a cada 30/15 dias, em 2.000
caminhos AR(1) de 90 dias por regime. A dupla recupera
quase toda a perda da janela 60 na troca única
(54,3%/54,3% de captura contra 61,5%/56,4% da janela
30 e 11,9%/34,7% da 60), é a melhor na troca a cada
30 dias (44,8%) e tudo colapsa na troca a cada 15 dias
(dupla 8,1%, janela 30 9,8%, janela 60 −0,6%). Com φ
estável captura 98,7% a φ = −0,4; a dose a φ = +0,1
volta para perto da janela 30.

### Recomendação: janela dupla é a forma de referência da família se a taxa de troca for de 30 dias ou mais; troca a cada 15 dias ou menos desliga o λ adaptativo inteiro (λ = 1) — o M9 mede a taxa antes de qualquer adoção

### O que o responsável pelo projeto precisa decidir (Tese 99)

1. A família λ adaptativo fecha na janela dupla como
   forma de referência para o M9 testar?
2. Se o M9 medir troca de sinal a cada ≤15 dias, o
   λ adaptativo é arquivado e o reset cheio segue?

Decidir junto com a T26, T36, T90, T91, T92, T93, T94,
T95, T96, T97, T98 e o pacote §10.

## Tese 100 — Troca de regime aleatória (Markov): o relógio era o vilão (tese radical, 2026-12-13)

Arquivo: `teses-radicais/T100_troca-markov.md`;
números de `simulation/sim_t100_troca_markov.py`
(self-checks OK, semente fixa 100), cenário 113 cruza os
mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T99 (troca periódica determinística
não é processo aleatório): φ ∈ {−0,4; +0,4} troca com
probabilidade diária 1/D, duração média
D ∈ {15; 30; 60; 120} dias, em 2.000 caminhos AR(1) de
90 dias por D. O colapso dos 15 dias era do relógio:
com D = 15 aleatório a rampa 30 captura 32,9% e a dupla
26,8% do ganho do oráculo (contra 9,8%/8,1%
determinístico). A janela dupla não vence a rampa 30
simples em nenhum D (empata em 30/120, perde em 15/60);
a janela 60 perde em toda a grade.

### Recomendação: a forma de referência da família volta a ser a rampa 0,10 janela 30; o critério de desligamento deixa de ser a taxa média de troca e passa a ser a distribuição de durações que o M9 medir

### O que o responsável pelo projeto precisa decidir (Tese 100)

1. A janela dupla é arquivada como otimização para
   troca determinística, e a rampa 30 volta a ser a
   referência para o M9?
2. O M9 mede a distribuição de durações de regime
   (não só a média) antes de qualquer adoção?

Decidir junto com a T26, T36, T90, T91, T92, T93, T94,
T95, T96, T97, T98, T99 e o pacote §10.

## Tese 101 — Durações assimétricas: quem é longo manda (tese radical, 2026-12-13)

Arquivo: `teses-radicais/T101_duracoes-assimetricas.md`;
números de `simulation/sim_t101_duracoes_assimetricas.py`
(self-checks OK, semente fixa 101), cenário 114 cruza os
mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T100 (Markov simétrico): durações
médias (D−, D+) de φ = −0,4/+0,4 em {(15,15); (15,60);
(60,15); (30,90); (90,30)} dias, em 2.000 caminhos
AR(1) de 90 dias por par. Quem é longo manda, não a
média: a rampa 30 captura 3,8% do ganho do oráculo em
(15,60) contra 85,4% em (60,15), e 37,0% em (30,90)
contra 87,6% em (90,30). O prêmio do oráculo é
US$ 868,37 em (15,60) contra US$ 4.028,74 em (60,15);
em (15,60) a rampa vence o λ = 1 em só 25,6% dos
caminhos. A janela dupla ressuscita sob assimetria
(19,0%/91,3% nos pares de soma 75).

### Recomendação: o M9 mede o par (D−, D+); reversão curta e rara deixa o λ = 1 como resposta por falta de prêmio, reversão longa reabre até a janela dupla

### O que o responsável pelo projeto precisa decidir (Tese 101)

1. O M9 mede o par de durações (D−, D+) — ou a fração
   de dias em reversão e a duração de cada lado — em
   vez de uma duração média única?
2. Se a reversão for o regime curto e raro, o λ
   adaptativo é arquivado por falta de prêmio; se for
   o longo, a janela dupla volta à mesa?

Decidir junto com a T26, T36, T90, T91, T92, T93, T94,
T95, T96, T97, T98, T99, T100 e o pacote §10.

## Tese 102 — Forma da duração: regime regular cega o estimador (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T102_forma-duracao.md`;
números de `simulation/sim_t102_forma_duracao.py`
(self-checks OK, semente fixa 102), cenário 115 cruza os
mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T101 (geométrica sem mínimo): mesma
duração média de 30 dias nos dois regimes, cinco formas
(GEOM, MIN15, MIN25, FIXO, MISTURA 5/55), em 2.000
caminhos AR(1) de 90 dias por forma. Regularidade
destrói a captura da rampa 30: GEOM 45,6% e MISTURA
50,6% do ganho do oráculo contra MIN15 5,1%, MIN25
−3,2% e FIXO −17,5% (vence o λ = 1 em só 41,2% dos
caminhos; a dupla não resgata, −19,9%). O prêmio do
oráculo fica entre US$ 2.251,20 e US$ 2.521,36 em
todas as formas — some a visão, não o prêmio. A
captura segue a fração de dias em regimes mais longos
que a janela (MISTURA 91,7%, GEOM 72,3%, MIN15 54,6%,
MIN25 40,2%, FIXO 0%): a cauda longa é o que dá
janelas puras ao estimador.

### Recomendação: o M9 mede a distribuição de durações — sobretudo a fração de dias em regimes mais longos que a janela — e não só o par de médias da T101; a geométrica das T100–T101 era generosa com o estimador

### O que o responsável pelo projeto precisa decidir (Tese 102)

1. O M9 mede a forma da distribuição de durações
   (fração de dias em regimes > janela), além do par
   (D−, D+) da T101?
2. Se a duração típica real for regular e perto da
   janela, o λ adaptativo com essa janela é arquivado
   (ou a janela encolhe — pergunta não medida)?

Decidir junto com a T26, T36, T90, T91, T92, T93, T94,
T95, T96, T97, T98, T99, T100, T101 e o pacote §10.

## Tese 103 — Janela curta resgata o estimador (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T103_janela-curta.md`;
números de `simulation/sim_t103_janela_curta.py`
(self-checks OK, semente fixa 103), cenário 116 cruza os
mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T102 (janela menor sob duração
regular não medida): rampas 0,10 com janelas 10/15/20/30
sob GEOM, MIN25 e FIXO (média 30 nos dois regimes), em
2.000 caminhos AR(1) de 90 dias por forma. Encolher a
janela resgata a captura monotonicamente: FIXO de −4,9%
(janela 30) a 55,2% (janela 10, vence o λ = 1 em 73,8%
dos caminhos contra 42,2%), MIN25 de −11,9% a 36,4% e
GEOM de 48,4% a 63,1%. O custo é dose (λ médio 0,57–0,58
e λ < 0,99 em 60–61% dos dias na janela 10, contra
0,62–0,63 e 54% na 30), não giro (FIXO: US$ 283.545,38
contra US$ 306.934,02). O ótimo medido é a borda da
grade — janela < 10 não foi medida.

### Recomendação: casar a janela com a distribuição de durações que o M9 medir (janela ≲ duração típica/2 já recupera metade do prêmio sob duração fixa); a cegueira da T102 era da janela, não do λ adaptativo

### O que o responsável pelo projeto precisa decidir (Tese 103)

1. A janela do estimador é parâmetro casado com a
   distribuição de durações medida pelo M9, e não fixa
   em 30?
2. Medir janela < 10 e rampa mais larga com janela
   curta antes de fechar o desenho do λ adaptativo?

Decidir junto com a T26, T36, T90, T91, T92, T93, T94,
T95, T96, T97, T98, T99, T100, T101, T102 e o pacote §10.

## Tese 104 — Janela mínima e rampa larga (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T104_janela-minima-rampa-larga.md`;
números de `simulation/sim_t104_janela_minima.py`
(self-checks OK, semente fixa 104), cenário 117 cruza os
mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T103 (janela < 10 e rampa mais larga
com janela curta não medidas): janelas 5/7/10 cruzadas
com larguras 0,10/0,20/0,30 sob GEOM, MIN25 e FIXO
(média 30 nos dois regimes), em 2.000 caminhos AR(1) de
90 dias por forma. A janela 5 perde nas três formas
(captura na largura 0,10: 42,2% GEOM, 29,9% MIN25,
31,5% FIXO; λ médio 0,50 e λ < 0,99 em 71,1% dos dias);
alargar a rampa ajuda a janela 5 (até 48,9%/34,4%/38,0%)
mas nunca alcança as janelas 7/10. O ótimo é interior:
W7L20 na GEOM (58,7%), W10L10 na MIN25 (49,3%), W10L30
na FIXO (52,0%), células vizinhas dentro do ruído de
amostragem; rampa larga sobe o giro monotonicamente
(FIXO janela 10: US$ 281.319,62 → US$ 305.071,09) e é
dose, não conserto de janela.

### Recomendação: janela de 7–10 dias com largura 0,10–0,20, casada com a distribuição de durações do M9; não encurtar abaixo de ~7 dias nem usar rampa larga para compensar janela mínima

### O que o responsável pelo projeto precisa decidir (Tese 104)

1. A janela do estimador fica em 7–10 dias (um quarto a
   um terço da duração típica), casada com o M9, em vez
   de janela mínima ou fixa em 30?
2. A largura da rampa é parâmetro de dose (0,10–0,20),
   aceitando o giro maior das larguras maiores?

Decidir junto com a T26, T36, T90, T91, T92, T93, T94,
T95, T96, T97, T98, T99, T100, T101, T102, T103 e o
pacote §10.

## Tese 105 — Custo do giro precificado (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T105_custo-do-giro.md`;
números de `simulation/sim_t105_custo_giro.py`
(self-checks OK, semente fixa 105), cenário 118 cruza os
mesmos números. Nada aplicado ao contrato.

Fecha a ressalva de NAV bruto da T104: custo de
0/2,5/5/10 bps sobre |trade| de cada rebalanceamento
diário para λ = 1, oráculo e W5L10/W7L10/W7L20/W10L10/
W10L30 sob GEOM, MIN25 e FIXO (média 30), em 2.000
caminhos AR(1) de 90 dias por forma. O custo é aliado
relativo do λ adaptativo: o λ = 1 gira
US$ 436.652,88–440.379,18 medianos contra
US$ 258.101–304.073 das adaptativas, o arrasto a
10 bps é US$ 420,93–423,30 contra US$ 243,92–294,42, e
a captura líquida sobe com o custo em todas as células
(W10L10: 64,9%/47,8%/41,0% a custo zero →
68,8%/52,8%/44,7% a 10 bps). O ranking da T104 não muda
em nenhum custo da grade e a janela 5 segue a pior; em
termos absolutos todo NAV cai — a captura sobe porque a
referência cai mais.

### Recomendação: não usar custo de giro (até 10 bps) como argumento contra o λ adaptativo nem para mudar janela/largura; precificar custo fixo por trade (keeper/gas) antes de concluir, pois esse pode inverter o sinal

### O que o responsável pelo projeto precisa decidir (Tese 105)

1. O custo de giro linear sai da lista de objeções ao
   λ adaptativo, mantendo janela 7–10 e largura
   0,10–0,20 da T104?
2. O custo fixo por trade (keeper/gas) entra na grade
   do M9/M4 antes de fechar o desenho do estimador?

Decidir junto com a T26, T36, T90, T91, T92, T93, T94,
T95, T96, T97, T98, T99, T100, T101, T102, T103, T104 e
o pacote §10.

## Tese 106 — Custo fixo por chamada (keeper/gas) (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T106_custo-fixo-chamada.md`;
números de `simulation/sim_t106_custo_fixo.py`
(self-checks OK, semente fixa 106), cenário 119 cruza os
mesmos números. Nada aplicado ao contrato.

Fecha a ressalva do custo fixo da T105: F de
US$ 0/0,5/2/10/50 por chamada para λ = 1, oráculo e
W10L10 diários e variantes com banda (só chama se
|trade-alvo| ≥ 1% ou 3% do NAV) sob GEOM, MIN25 e FIXO
(média 30), em 2.000 caminhos AR(1) de 90 dias por
forma. O fixo diário é imposto neutro: toda política
diária paga 90 chamadas, o arrasto a F = 10 é
US$ 882,95–902,19 para todas e a captura do W10L10
quase não se move de F = 0 a F = 10 (69,8% → 70,5%
GEOM, 49,4% → 50,7% MIN25, 54,8% → 53,8% FIXO) — não
inverte o sinal contra o λ adaptativo. A banda de 3%
corta o W10L10 para 38 chamadas sem custar NAV mediano
já a F = 0 (US$ 87.875,92 contra US$ 87.766,74 GEOM;
US$ 85.934,30 contra US$ 85.592,66 MIN25; −US$ 16,17
FIXO), e a F = 50 até o L1B3 passa o W10L10 diário nas
três formas; captura acima de 100% a F = 50 mede a
régua do oráculo diário, não a regra. Fixo é pergunta
de escala do vault (F = 10/dia ≈ 1% do NAV em 90 dias
a US$ 90.000, ≈ 0,1% a US$ 900.000).

### Recomendação: banda de chamada ~3% do NAV entra no desenho junto de janela 7–10 e largura 0,10–0,20; custo fixo sai das objeções ao λ adaptativo, com F cotado no M4 e combinado ao custo linear da T105 antes de fechar

### O que o responsável pelo projeto precisa decidir (Tese 106)

1. A banda de chamada de ~3% do NAV (38 chamadas/
   trimestre no W10L10) entra no desenho, aceitando
   delta derivado entre chamadas?
2. O custo fixo por chamada sai da lista de objeções
   ao λ adaptativo, com F real cotado no M4 (keeper/
   gas na venue e na escala do vault)?

Decidir junto com a T26, T36, T90, T91, T92, T93, T94,
T95, T96, T97, T98, T99, T100, T101, T102, T103, T104,
T105 e o pacote §10.

## Tese 107 — Custo fixo + linear combinados, oráculo com banda (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T107_custo-combinado-oraculo-banda.md`;
números de `simulation/sim_t107_custo_combinado.py`
(self-checks OK, semente fixa 107), cenário 120 cruza os
mesmos números. Nada aplicado ao contrato.

Fecha as duas ressalvas restantes da T106: fixo
F ∈ {0; 10; 50} US$/chamada × linear c ∈ {0; 5; 10} bps
sobre |trade| para L1 diário, L1B3, W10L10 diário,
W10L10B3 e oráculo com banda de 3% (ORAB3) sob GEOM,
MIN25 e FIXO (média 30), em 2.000 caminhos AR(1) de 90
dias por forma. Os custos simplesmente somam: a
interação mediana a F = 50, c = 10 bps vai de −US$ 2,17
a −US$ 10,52 contra arrastos combinados de
US$ 2.076,28–4.859,88 — precificar um de cada vez
(T105/T106) não distorceu nada. Com o ORAB3 de régua, a
captura do W10L10B3 fica abaixo de 100% em toda a grade
e sobe com o custo (78,9%/46,9%/56,6% a custo zero →
94,5%/79,9%/76,8% a F = 50, c = 10 bps); nesse extremo
a banda corta o arrasto mediano a US$ 2.076,28–2.106,17
contra US$ 4.823,32–4.859,88 do L1 diário, e o W10L10
diário fica atrás até do L1B3 em MIN25/FIXO. A banda,
não o λ, é o que protege o NAV quando a chamada é cara.

### Recomendação: desenho janela 7–10 / largura 0,10–0,20 / banda ~3% fecha a sequência de custos T105–T107; cotar F e c reais no M4 e parar de precificar custo um de cada vez

### O que o responsável pelo projeto precisa decidir (Tese 107)

1. A sequência de custos fecha aqui — banda ~3% como
   política de chamada e F/c reais cotados no M4 — ou
   ainda falta alguma forma de custo (funding já é M8;
   gas estocástico correlacionado é a ressalva viva)?

Decidir junto com a T26, T36, T90, T91, T92, T93, T94,
T95, T96, T97, T98, T99, T100, T101, T102, T103, T104,
T105, T106 e o pacote §10.

## Tese 108 — Banda sobre o desvio de delta, não sobre o trade (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T108_banda-delta.md`;
números de `simulation/sim_t108_banda_delta.py`
(self-checks OK, semente fixa 108), cenário 121 cruza os
mesmos números. Nada aplicado ao contrato.

Testa a definição de banda da T106/T107:
|trade-alvo| = λ × |desvio de delta|, então a λ = 0,25 a
banda-trade de 3% só chama com desvio de 12% do NAV.
W10L10 e oráculo sob BT3 (3% sobre o trade) contra
BD3/BD6/BD12 (3%/6%/12% sobre o desvio pré-chamada
|delta_pre + NAV| / NAV), a F ∈ {0; 10; 50} US$/chamada
× c ∈ {0; 10} bps, sob GEOM, MIN25 e FIXO (média 30), em
2.000 caminhos AR(1) de 90 dias por forma. A BD3 chama 63
vezes contra 38 da BT3, carrega desvio médio de
2,92–2,99% contra 3,95–4,00%, e perde NAV assim que a
chamada custa (arrasto a F = 50, c = 10 bps de
US$ 3.315,39–3.363,27 contra US$ 2.038,16–2.097,66); a
BD6 iguala o número de chamadas (42) sem ganhar; a BD12
(20 chamadas) tem o maior NAV W10L10 com F alto
(US$ 84.669,47/85.717,36/86.476,72) ao preço de desvio
médio carregado de 5,65–5,67%. Nenhuma banda diária limita
o pico: o desvio máximo pré-chamada mediano fica entre
19,2% e 26,4% em toda política, L1 diário incluído — a
banda limita a persistência, nunca o salto de um dia.

### Recomendação: manter a banda sobre |trade-alvo| ~3% do NAV; a largura é o eixo custo × fidelidade de delta, precificado pelo F real do M4

### O que o responsável pelo projeto precisa decidir (Tese 108)

1. A banda continua definida sobre o trade (BT3), com a
   largura casada ao F cotado no M4 — aceitando desvio
   médio carregado de ~4% (BT3) ou ~5,7% (BD12) se a
   chamada for cara?
2. O teto de desvio de delta entra na promessa do
   produto? Se sim, ele exige keeper intradia (nenhuma
   banda diária o entrega) e o custo disso entra no M4.

Decidir junto com a T26, T36, T90, T91, T92, T93, T94,
T95, T96, T97, T98, T99, T100, T101, T102, T103, T104,
T105, T106, T107 e o pacote §10.

## Tese 109 — Gas correlacionado com a volatilidade (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T109_gas-correlacionado.md`;
números de `simulation/sim_t109_gas_correlacionado.py`
(self-checks OK, semente fixa 109), cenário 122 cruza os
mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T106–T108 (gas estocástico
correlacionado não modelado): mesmo F médio
incondicional F̄ alocado como CONST, LIN (F ∝ |r|) ou
QUAD (F ∝ r²), para L1/W10L10 diários, W10L10 sob
BT3/BD3/BD12 e oráculo BT3, a F̄ ∈ {10; 50} US$/chamada
× c ∈ {0; 10} bps, sob GEOM, MIN25 e FIXO (média 30),
em 2.000 caminhos AR(1) de 90 dias por forma. A
correlação é imposto seletivo sobre a banda: o F médio
pago por chamada fica em 0,98–1,00×F̄ no diário, sobe
para 1,34–1,35×F̄ (LIN) e 1,50–1,51×F̄ (QUAD) na BT3 e
até 1,94–1,98×F̄ na BD12/QUAD; o arrasto da BT3 a
F̄ = 50, c = 10 bps sobe de US$ 2.079,53–2.100,04
(CONST) para US$ 2.713,92–2.748,93 (LIN) e
US$ 2.994,97–3.028,32 (QUAD), de ~42% para ~56%/~63%
do arrasto do L1 diário. O ranking da T108 (BD12 > BT3
> BD3 > diário) não inverte em nenhum modo; a margem
encolhe (BT3 vence o L1 em 79,6–88,9% sob QUAD contra
90,9–95,5% sob CONST).

### Recomendação: manter a banda-trade ~3%, mas cotar no M4 o F condicional aos dias de chamada (1,3–2,0× o F médio do calendário na grade), não a média incondicional

### O que o responsável pelo projeto precisa decidir (Tese 109)

1. A cotação de keeper/gas do M4 mede o F nos dias de
   movimento grande (condicional à chamada), aceitando
   que a largura ótima da banda se desloca para bandas
   mais largas do que o modelo de F constante sugere?
2. O keeper pode esperar horas pelo gas cair antes de
   chamar (pagando menos que o modelo, ao custo de
   desvio carregado por mais tempo)? Isso entra no
   desenho da Fase 2?

Decidir junto com a T26, T36, T90, T91, T92, T93, T94,
T95, T96, T97, T98, T99, T100, T101, T102, T103, T104,
T105, T106, T107, T108 e o pacote §10.

## Tese 110 — Espera pelo gas cair (keeper paciente) (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T110_espera-gas.md`;
números de `simulation/sim_t110_espera_gas.py`
(self-checks OK, semente fixa 110), cenário 123 cruza os
mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T109 (espera pelo gas cair não
modelada): BT3E1/BT3E2 e BD12E1 adiam a chamada por até
1 ou 2 dias quando o gatilho dispara com F_t > 1,5×F̄,
com teto duro de desvio pré-chamada ≥ 20% do NAV,
espera diária como proxy pessimista da espera de horas,
sob gas LIN/QUAD a F̄ ∈ {10; 50} US$/chamada ×
c ∈ {0; 10} bps, GEOM, MIN25 e FIXO (média 30), em
2.000 caminhos AR(1) de 90 dias por forma. A espera
apaga o prêmio de seleção da T109: F médio/chamada da
BT3 cai de 1,34–1,35×F̄ (LIN) e 1,49–1,51×F̄ (QUAD)
para 1,00–1,01×F̄ e 0,89–0,91×F̄, chamadas de 38–39
para 31–32, desvio médio carregado de ~4,0% para
~5,2%. Mas só paga com F̄ alto: a F̄ = 50, c = 10 bps,
BT3E1 passa a BT3 em US$ 323,07–513,70 (LIN) e
US$ 688,07–940,72 (QUAD) de NAV mediano; a F̄ = 10
perde em todas as células (−US$ 57,55 a −US$ 478,94).
Equilíbrio interpolado em F̄ ≈ US$ 14–32/chamada nesta
escala de NAV; o segundo dia de espera nunca paga
(BT3E2 abaixo da BT3E1 em todas as células a
F̄ = 50, c = 10 bps).

### Recomendação: keeper paciente de 1 dia (limiar ~1,5×F̄, teto de desvio) só se o F condicional cotado no M4 passar do ponto de equilíbrio na escala do vault; abaixo dele, chamar na hora

### O que o responsável pelo projeto precisa decidir (Tese 110)

1. O desenho da Fase 2 inclui espera pelo gas cair
   (horas, com teto de desvio), ligada só quando o F
   condicional do M4 superar o equilíbrio na escala
   do vault?
2. Limiar e teto de desvio entram na grade do M4/M9
   antes de fixar os valores (1,5×/20% são grade,
   não medição)?

Decidir junto com a T26, T36, T90, T91, T92, T93, T94,
T95, T96, T97, T98, T99, T100, T101, T102, T103, T104,
T105, T106, T107, T108, T109 e o pacote §10.

## Tese 111 — Limiar e teto da espera pelo gas (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T111_limiar-teto-espera.md`;
números de `simulation/sim_t111_limiar_teto_espera.py`
(self-checks OK, semente fixa 111), cenário 124 cruza
os mesmos números. Nada aplicado ao contrato.

Varre o par que a T110 deixou arbitrário: BT3E1
(espera máxima de 1 dia) com limiar ∈ {1,0; 1,25;
1,5; 2,0; 3,0}×F̄ × teto de desvio ∈ {10%; 20%;
30%} do NAV, sob gas LIN/QUAD a F̄ ∈ {10; 50}
US$/chamada, c = 10 bps, GEOM, MIN25 e FIXO
(média 30), em 2.000 caminhos AR(1) de 90 dias por
forma. O ótimo está na borda inferior do limiar: a
F̄ = 50, a melhor das 15 células é limiar 1,0× nas
seis combinações modo × forma (teto 30% em quatro,
20% em duas); limiar 1,0×/teto 20% ganha da BT3 em
US$ 494,86–811,58 de NAV mediano, enquanto o par da
T110 (1,5×/20%) ganha só US$ 115,26–241,64 sob LIN
(perto do topo sob QUAD, US$ 690,71–979,28). Teto
de 10% é interruptor desligado (2–3 adiamentos,
ganho −US$ 59,14 a +US$ 175,92); limiar 3,0× desliga
a espera sob LIN (~zero) mas não sob QUAD
(+US$ 292,33–450,89). Nenhum par resgata F̄ baixo:
a F̄ = 10, só 3 das 90 células vencem a BT3,
nenhuma por mais de US$ 100.

### Recomendação: se a espera entrar (F do M4, T110), limiar 1,0–1,25×F̄ e teto de 20% do NAV; teto de 10% equivale a não esperar, e limiar < 1,0× entra na próxima varredura antes de fixar o valor

### O que o responsável pelo projeto precisa decidir (Tese 111)

1. O platô limiar baixo/teto ≥ 20% substitui o par
   1,5×/20% da T110 como desenho candidato da
   espera, condicionado ao F do M4?
2. O teto fica em 20% (prudente) ou 30% (mais NAV
   mediano sob QUAD, desvio pré-chamada maior
   durante a espera)?

Decidir junto com a T26, T36, T90, T91, T92, T93,
T94, T95, T96, T97, T98, T99, T100, T101, T102,
T103, T104, T105, T106, T107, T108, T109, T110 e o
pacote §10.

## Tese 112 — Limiar abaixo de 1,0× na espera pelo gas (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T112_limiar-baixo-espera.md`;
números de `simulation/sim_t112_limiar_baixo_espera.py`
(self-checks OK, semente fixa 112), cenário 125 cruza
os mesmos números. Nada aplicado ao contrato.

Varre abaixo da borda onde a T111 achou o ótimo:
BT3E1 (espera máxima de 1 dia) com limiar ∈ {0; 0,5;
0,75; 1,0; 1,25}×F̄ × teto de desvio ∈ {20%; 30%;
40%} do NAV, sob gas LIN/QUAD a F̄ ∈ {10; 50}
US$/chamada, c = 10 bps, GEOM, MIN25 e FIXO
(média 30), em 2.000 caminhos AR(1) de 90 dias por
forma. O ótimo continua descendo: a F̄ = 50, a
melhor das 15 células é limiar 0 (adiar sempre 1
dia) em quatro das seis combinações modo × forma,
0,5× em uma e 0,75× em uma; limiar 0/teto 30% ganha
da BT3 em US$ 705,46–1.307,89 (LIN) e US$
1.028,95–1.388,96 (QUAD) de NAV mediano. Mas não é
timing de gas: limiar 0 paga 0,94–1,22×F̄ por
chamada (mais que limiar 1,0×) e vence chamando
19–20 vezes contra 38–39 da BT3 — cadência de reset
mais lenta, desvio médio carregado de 6,1–6,6% do
NAV e fração de caminhos vencendo o L1 menor. Teto
de 30% basta; 40% é ruído. A F̄ = 10, zero das 90
células vence a BT3 (melhor −US$ 128,97): a espera
a F̄ baixo perde sempre.

### Recomendação: limiar não tem ótimo interior — antes de adotar o keeper paciente, comparar limiar 0/teto 30% contra banda larga sem espera com chamadas casadas (T108); se a banda empata, ela é mais simples e dispensa cotação de gas em tempo real

### O que o responsável pelo projeto precisa decidir (Tese 112)

1. A espera entra como regra de gas (limiar
   0–0,75×/teto 30%) ou o mesmo efeito é buscado
   pela largura da banda, sem depender de F em
   tempo real?
2. Desvio médio ~6% e fração de vitória menor são
   preço aceitável pelo ganho de mediana a F alto?

Decidir junto com a T26, T36, T90, T91, T92, T93,
T94, T95, T96, T97, T98, T99, T100, T101, T102,
T103, T104, T105, T106, T107, T108, T109, T110,
T111 e o pacote §10.


## Tese 113 — Banda larga sem espera, chamadas casadas (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T113_banda-larga-casada.md`;
números de `simulation/sim_t113_banda_larga_casada.py`
(self-checks OK, semente fixa 113), cenário 126 cruza
os mesmos números. Nada aplicado ao contrato.

A comparação que a T112 pediu: limiar 0/teto 30%
(20 chamadas em 90 dias) contra regras sem espera e
sem cotação de gas em tempo real, com chamadas
casadas — banda-trade larga BT4,5/BT6/BT9,
banda-delta larga BD9/BD12/BD18 e cadência fixa de
calendário CAD2/CAD3/CAD2LIVRE — sob gas LIN/QUAD a
F̄ ∈ {10; 50} US$/chamada, c = 10 bps, GEOM, MIN25
e FIXO (média 30), em 2.000 caminhos AR(1) de 90
dias por forma. A F̄ = 50, BT6 (21 chamadas) empata
com o limiar 0 (vence 3 das 6 combinações modo ×
forma, −US$ 463,37 a +US$ 455,78 de NAV mediano),
com desvio médio carregado menor (5,8–6,0% contra
6,4–6,6% do NAV), fração vencendo o L1 maior
(83,5–90,9% contra 80,2–88,7%) e F médio/chamada de
1,52–1,84×F̄ contra 0,97–1,01×F̄ — parte do ganho é
dose de λ (NAV bruto maior), não economia de custo.
BT9 (14 chamadas, desvio 7,1–7,3%) ganha do limiar
0 em 5 das 6 combinações. BD12, com exatamente 20
chamadas, perde em 5 das 6; CAD2 perde em 4 das 6.
A F̄ = 10, BT4,5/BT6/BT9 ganham da BT3 nas 6
combinações (+US$ 149,02 a +US$ 475,38) enquanto a
espera perde nas 6: a largura de 3% é que está em
questão, não só o F alto.

### Recomendação: largura de banda vira o eixo principal (BT6–BT9, casada ao F do M4 e ao teto de desvio da promessa); keeper paciente só como refinamento opcional, se banda larga + espera vencer a banda larga sozinha (não medido)

### O que o responsável pelo projeto precisa decidir (Tese 113)

1. O eixo de desenho passa a ser a largura da
   banda (BT6–BT9), com a espera rebaixada a
   refinamento opcional condicionado ao F do M4?
2. Desvio médio de 5,8–7,3% do NAV é preço
   aceitável, ou a promessa fixa um teto de desvio
   que exige keeper intradia (T108)?

Decidir junto com a T26, T36, T90, T91, T92, T93,
T94, T95, T96, T97, T98, T99, T100, T101, T102,
T103, T104, T105, T106, T107, T108, T109, T110,
T111, T112 e o pacote §10.


## Tese 114 — Largura extrema e banda larga com espera (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T114_largura-extrema-espera.md`;
números de `simulation/sim_t114_largura_extrema_espera.py`
(self-checks OK, semente fixa 114), cenário 127 cruza
os mesmos números. Nada aplicado ao contrato.

Fecha as duas bordas da T113: BT12/BT15/BT18 além da
BT9, banda larga com espera de 1 dia (1,0×/20% e
0/30%) e o desvio máximo carregado de cada largura,
sob gas LIN/QUAD a F̄ ∈ {10; 50} US$/chamada,
c = 10 bps, GEOM, MIN25 e FIXO (média 30), em 2.000
caminhos AR(1) de 90 dias por forma. O NAV bruto tem
pico interior em BT9–BT12 e o líquido a F̄ = 10
também (+US$ 522,04 a +US$ 749,79 sobre a BT3), mas
a F̄ = 50 o líquido ainda sobe até a borda BT18
(6 chamadas, +US$ 1.853,50 a +US$ 2.586,36 sobre a
BT3): a F alto quem limita a largura é a promessa —
desvio máximo carregado mediano de 16,0–16,4% do NAV
na BT3 (p90 23,0–23,4%), 23,2–23,3% na BT6,
30,5–31,3% na BT9, 32,3–33,3% na BT12 e 34,4–35,4%
na BT18 (p90 61,7–64,3%), com a fração vencendo o L1
caindo com a largura. Espera sobre banda larga não
se paga: a F̄ = 10 perde da mesma banda sem espera
nas 30 células, a F̄ = 50 o limiar 1,0× vence só 5
das 18, e o limiar 0 sobre a BT6 (12 chamadas) é só
outra cadência que perde da BT9 sem espera.

### Recomendação: candidato segue BT6–BT9 casado ao F do M4; espera sai do desenho candidato (nem como refinamento); BT12+ só se a promessa aceitar desvio máximo mediano acima de 30% do NAV

### O que o responsável pelo projeto precisa decidir (Tese 114)

1. Quanto desvio máximo a promessa tolera — é isso,
   e não o NAV, que fixa o teto da largura (BT6
   ~23%, BT9 ~31%, BT12 ~33% de desvio máximo
   mediano)?
2. A espera sai do desenho candidato, voltando só
   se o F real do M4 for muito maior que US$ 50
   nesta escala ou se a espera intradia mudar o
   sinal?

Decidir junto com a T26, T36, T90, T91, T92, T93,
T94, T95, T96, T97, T98, T99, T100, T101, T102,
T103, T104, T105, T106, T107, T108, T109, T110,
T111, T112, T113 e o pacote §10.


## Tese 115 — Banda larga com teto de desvio, gatilho OR (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T115_banda-teto-desvio.md`;
números de `simulation/sim_t115_banda_teto_desvio.py`
(self-checks OK, semente fixa 115), cenário 128 cruza
os mesmos números. Nada aplicado ao contrato.

Precifica a promessa que a T114 deixou aberta:
BT6/BT9/BT12 com teto de desvio pré-chamada em
{15%; 20%; 25%; 30%} do NAV como gatilho OR (a banda
de trade sozinha exige desvio ≥ banda/λ — BT9 com
λ = 0,25 só chama com 36% de desvio), sob gas
LIN/QUAD a F̄ ∈ {10; 50} US$/chamada, c = 10 bps,
GEOM, MIN25 e FIXO (média 30), em 2.000 caminhos
AR(1) de 90 dias por forma. O teto entrega: o desvio
máximo carregado mediano da BT9 cai de 30,6–31,0% do
NAV (p90 35,9–36,7%) para 19,9% (p90 27,4–28,1%) com
teto de 20%, chamando 16–17× contra 14× e custando
US$ 84,33 a US$ 252,20 de NAV mediano a F̄ = 10 e
US$ 214,34 a US$ 521,16 a F̄ = 50, com a fração
vencendo o L1 subindo com o teto. A F̄ = 50, BT12D20
(13 chamadas, desvio máximo 19,9%) domina a BT6
(21 chamadas, 23,2%) em NAV, chamadas e desvio nas
6 células modo × forma (+US$ 80,05 a +US$ 412,02); a
F̄ = 10 o sinal inverte em 5 das 6. Teto ≥ banda/0,25
nunca morde (BT6D25/BT6D30 idênticas à BT6). O desvio
pós-decisão passa do teto nominal (D15 entrega
~17,5%): teto no fechamento não é teto intradia.

### Recomendação: candidato vira par (banda, teto) casado ao F do M4 e ao desvio prometido — BT9D20–BT9D25 como base, BT12D20 se o F real for alto, BT6 pura só com F baixo

### O que o responsável pelo projeto precisa decidir (Tese 115)

1. Qual desvio máximo mediano a promessa declara
   (~20% com BT9D20/BT12D20, ~24% com BT9D25, ~23%
   sem teto na BT6) — e o preço em NAV mediano
   dessa declaração é aceitável?
2. O segundo gatilho (teto de desvio) entra no
   desenho candidato do keeper, com a regra
   teto < banda/0,25?

Decidir junto com a T26, T36, T90, T91, T92, T93,
T94, T95, T96, T97, T98, T99, T100, T101, T102,
T103, T104, T105, T106, T107, T108, T109, T110,
T111, T112, T113, T114 e o pacote §10.

## Tese 116 — Reset total no gatilho de teto (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T116_reset-total-teto.md`;
números de `simulation/sim_t116_reset_teto.py`
(self-checks OK, semente fixa 116), cenário 129 cruza
os mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T115: pares (banda, teto) da T115
(BT6D15, BT9D15/D20/D25, BT12D15/D20) com reset total
(λ = 1) só quando o teto de desvio dispara, banda
sozinha seguindo parcial W10L10, sob gas LIN/QUAD a
F̄ ∈ {10; 50} US$/chamada, c = 10 bps, GEOM, MIN25 e
FIXO (média 30), em 2.000 caminhos AR(1) de 90 dias
por forma. O reset entrega o teto no p90, não na
mediana: desvio máximo carregado p90 cai para logo
abaixo do teto nominal em todos os pares (D15
24,8–25,8% → 14,9% do NAV, D20 27,3–28,1% → 19,8%,
D25 30,0–30,9% → 24,7%), enquanto a mediana mal se
move no D20/D25 (19,9% → 18,8–18,9%). Chamadas caem
1–3, giro sobe US$ 12,6 mil a US$ 38,0 mil, NAV
mediano ambíguo contra o par parcial (−US$ 859,43 a
+US$ 370,67) e fração vencendo o L1 sobe nas 72
células. BT12D20R perde da BT6 sem teto a F̄ = 10 nas
6 células — a dominância da T115 era do par parcial.

### Recomendação: candidato ganha terceiro eixo (banda, teto, reset?) — reset total se a promessa declarada é p90 de desvio máximo ≤ teto, par parcial da T115 se a promessa é mediana; reset não autoriza alargar a banda

### O que o responsável pelo projeto precisa decidir (Tese 116)

1. A promessa de desvio é mediana ou p90 — é isso que
   decide se o reset total entra no desenho candidato?
2. O giro extra do reset (US$ 12,6–38,0 mil/90 dias
   nesta escala, a c = 10 bps) é aceitável pelo p90
   entregue?

Decidir junto com a T26, T36, T90, T91, T92, T93,
T94, T95, T96, T97, T98, T99, T100, T101, T102,
T103, T104, T105, T106, T107, T108, T109, T110,
T111, T112, T113, T114, T115 e o pacote §10.

## Tese 117 — Reset parcial reforçado no teto (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T117_reset-parcial-teto.md`;
números de `simulation/sim_t117_reset_parcial_teto.py`
(self-checks OK, semente fixa 117), cenário 130 cruza
os mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T116: pisos de λ {0,50; 0,75;
0,90} só no gatilho de teto (trade = max(λ da rampa,
piso) × desvio) nos pares BT9D15, BT9D20 e BT12D20,
contra o par parcial e o reset total, sob gas
LIN/QUAD a F̄ ∈ {10; 50} US$/chamada, c = 10 bps,
GEOM, MIN25 e FIXO (média 30), em 2.000 caminhos
AR(1) de 90 dias por forma. O piso 0,50 já entrega o
teto no p90 (D15 24,2–25,6% → 15,0–15,2% do NAV
contra 14,9% do reset total; D20 26,2–28,1% → 19,9%
contra 19,8%) com US$ 16,5–29,5 mil a menos de giro
que o reset; o piso 0,75 empata com o reset em
fração vencendo o L1 (36/36 células por piso contra
o parcial) com US$ 9,5–21,1 mil a menos de giro;
NAV mediano ambíguo em todas as variantes. Correção
de medição: sufixo das linhas de disparos do CSV
T116/T117 trocado de R para H (colidia com o nome da
regra de reset, 90 chaves duplicadas na T116), assert
de chaves únicas, CSVs regenerados, nenhum número da
T116 muda.

### Recomendação: terceiro eixo é dose (banda, teto, piso de λ) — Q50 se a promessa é p90 com giro mínimo, Q75 como compromisso de confiabilidade, reset total só se a promessa for desvio pós-decisão zerado ou desvio médio mínimo; candidato BT9D20Q50/Q75

### O que o responsável pelo projeto precisa decidir (Tese 117)

1. Qual piso de λ no teto (0,50/0,75/0,90/1) entra
   no desenho candidato, dada a promessa declarada?
2. O giro economizado pelo piso compensa o desvio
   médio carregado maior que o do reset total?

Decidir junto com a T26, T36, T90, T91, T92, T93,
T94, T95, T96, T97, T98, T99, T100, T101, T102,
T103, T104, T105, T106, T107, T108, T109, T110,
T111, T112, T113, T114, T115, T116 e o pacote §10.

## Tese 118 — Piso baixo e piso adaptativo no teto (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T118_piso-baixo-adaptativo.md`;
números de `simulation/sim_t118_piso_baixo_adaptativo.py`
(self-checks OK, semente fixa 118), cenário 131 cruza
os mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T117: pisos fixos Q25/Q35 contra
a âncora Q50 e pisos adaptativos A50/A75 (λ
dimensionado para deixar o desvio pós-decisão em
50%/75% do teto nominal) nos pares BT9D15, BT9D20 e
BT12D20, contra o par parcial, sob gas LIN/QUAD a
F̄ ∈ {10; 50} US$/chamada, c = 10 bps, GEOM, MIN25 e
FIXO (média 30), em 2.000 caminhos AR(1) de 90 dias
por forma. O Q25 é exatamente o parcial (o mínimo da
rampa W10L10 já é 0,25; diferença zero nas 36
células); o Q35 não entrega o p90 do teto (D20
21,9–22,9% do NAV contra 19,9% do Q50), logo o
limiar do piso fixo está entre 0,35 e 0,50; o
adaptativo A75 entrega o mesmo p90 do Q50 (D15
14,9%, D20 19,9%) com US$ 2,3–4,4 mil a menos de
giro, ao custo de ~1 ponto de fração vencendo o L1;
o A50 supera o Q50 nessa fração em 34 das 36 células
com US$ 0,2–3,4 mil a mais de giro e resíduo
limitado mesmo no salto de +20% (onde o Q50 deixa
25,6% e dispara de novo no dia seguinte); NAV
mediano ambíguo em todas as variantes.

### Recomendação: terceiro eixo ganha forma (dose fixa × proporcional ao evento) — A75 se a promessa é p90 com giro mínimo, A50 se é confiabilidade/cauda, piso fixo só perto de 0,50; candidato BT9D20A75/A50

### O que o responsável pelo projeto precisa decidir (Tese 118)

1. A dose no teto é fixa (Q50) ou adaptativa
   (A75/A50), dada a promessa declarada?
2. O giro economizado pelo A75 compensa ~1 ponto
   de fração vencendo o L1 abaixo do Q50?

Decidir junto com a T26, T36, T90, T91, T92, T93,
T94, T95, T96, T97, T98, T99, T100, T101, T102,
T103, T104, T105, T106, T107, T108, T109, T110,
T111, T112, T113, T114, T115, T116, T117 e o
pacote §10.


## Tese 119 — Resíduo adaptativo fino no teto (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T119_residuo-adaptativo-fino.md`;
números de `simulation/sim_t119_residuo_adaptativo_fino.py`
(self-checks OK, semente fixa 119), cenário 132 cruza
os mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T118: resíduos adaptativos
A60/A85/A90/A100 contra as âncoras A50/A75, o piso
fixo Q50 e o par parcial, nos pares BT9D15, BT9D20
e BT12D20, sob gas LIN/QUAD a F̄ ∈ {10; 50}
US$/chamada, c = 10 bps, GEOM, MIN25 e FIXO
(média 30), em 2.000 caminhos AR(1) de 90 dias
por forma. A85/A90 ainda entregam o p90 do teto
(D15 14,9%, D20 19,9% do NAV, igual ao Q50) com
US$ 0,7–3,3 mil a menos de giro que o A75, ao
custo de 0–1 chamada a mais e ~1 ponto de fração
vencendo o L1; o A100, que mira resíduo igual ao
teto, vaza a promessa (p90 D15 15,1–15,6%, D20
20,1–20,5%) porque o F do dia empurra o
pós-decisão acima do teto e re-dispara; o A60
supera o A75 em fração vencendo o L1 em 35 das
36 células pagando US$ 2,3–5,4 mil de giro; NAV
mediano ambíguo.

### Recomendação: resíduo entre 50% e 90% do teto entrega o mesmo p90 — A85/A90 se a promessa é p90 com giro mínimo, A60/A50 se é confiabilidade, A100 fora; candidato BT9D20A85/A60

### O que o responsável pelo projeto precisa decidir (Tese 119)

1. Qual resíduo-alvo (60%, 75% ou 85–90% do
   teto), dada a promessa declarada?
2. O giro economizado pelo A85/A90 compensa
   ~1 ponto de fração vencendo o L1 e 0–1
   chamada a mais?

Decidir junto com a T26, T36, T90, T91, T92, T93,
T94, T95, T96, T97, T98, T99, T100, T101, T102,
T103, T104, T105, T106, T107, T108, T109, T110,
T111, T112, T113, T114, T115, T116, T117, T118 e
o pacote §10.

## Tese 120 — Reforço também na banda (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T120_reforco-na-banda.md`;
números de `simulation/sim_t120_reforco_banda.py`
(self-checks OK, semente fixa 120), cenário 133 cruza
os mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T119: pisos fixos Q50B/Q75B/Q90B
em toda chamada (banda ou teto) contra o Q50 só-teto,
as âncoras adaptativas A75/A90 só-teto e o par
parcial, nos pares BT9D15, BT9D20 e BT12D20, sob gas
LIN/QUAD a F̄ ∈ {10; 50} US$/chamada, c = 10 bps,
GEOM, MIN25 e FIXO (média 30), em 2.000 caminhos
AR(1) de 90 dias por forma. O Q50B é quase
redundante (fração vencendo o L1 e giro mediano
idênticos ao Q50 nas 36 células, NAV mediano de
−US$ 47 a US$ 0): piso q na banda só morde fora do
teto se banda/q < teto, o que pede q > 0,60 no
BT9D15/BT12D20 e deixa janela estreita no BT9D20.
Q75B/Q90B compram fração vencendo o L1 nas 36
células contra o A75 (+0,15 a +3,30 pontos) e
desvio médio menor, pagando US$ 8,2–25,6 mil de
giro, com 1–2 chamadas a menos e NAV mediano
ambíguo; o p90 do teto não se move.

### Recomendação: reforço na banda só existe acima de q = banda/teto e compra confiabilidade, não a promessa p90 — candidato segue BT9D20A75/A90 ou Q50; Q75B só se a promessa for desvio médio/fração vencendo

### O que o responsável pelo projeto precisa decidir (Tese 120)

1. A promessa declarada é o teto p90 (reforço
   só-teto basta) ou também desvio médio/fração
   vencendo o L1 (Q75B entra)?
2. O giro extra do Q75B compensa a
   confiabilidade comprada?

Decidir junto com a T26, T36, T90, T91, T92, T93,
T94, T95, T96, T97, T98, T99, T100, T101, T102,
T103, T104, T105, T106, T107, T108, T109, T110,
T111, T112, T113, T114, T115, T116, T117, T118,
T119 e o pacote §10.

## Tese 121 — Largura da banda com reforço (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T121_largura-com-reforco.md`;
números de `simulation/sim_t121_largura_reforco.py`
(self-checks OK, semente fixa 121), cenário 134 cruza
os mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T120: pares BT6D20, BT9D20,
BT15D20 e BT18D20 em parcial, Q50/A75 só-teto e
Q75B/Q90B em toda chamada, sob gas LIN/QUAD a
F̄ ∈ {10; 50} US$/chamada, c = 10 bps, GEOM, MIN25
e FIXO (média 30), em 2.000 caminhos AR(1) de 90
dias por forma. O p90 do desvio máximo fica em
19,8–19,9% do NAV nas quatro larguras com reforço
só-teto (parcial: 26,6–28,1%); a largura troca
chamadas/giro por desvio médio (A75: BT6 21–22
chamadas e 5,29%, BT9 16 e 5,96%, BT15 10–11 e
7,34%, BT18 9 e 7,98%) e o ranking de NAV mediano
inverte com o F̄ (BT15D20A75 perde do BT9D20A75 a
F̄ = 10 nas 6 células e ganha a F̄ = 50 nas 6;
BT6D20A75 faz o inverso). O Q75B vence o A75 em
fração vencendo o L1 nas 48 células pagando
US$ 8,2–12,2 mil de giro, mas não resgata a
confiabilidade da banda larga (BT15D20Q75B segue
−2,55 a −7,45 pontos atrás do BT9D20Q75B); no
BT15D20/BT18D20 o piso nem morde fora do teto
(q ≤ banda/teto) — o ganho é dose no teto.

### Recomendação: largura e dose não se substituem — candidato segue BT9D20A75; BT6 só com F̄ baixo, BT15 só com F̄ alto e promessa p90+NAV; cotar o F real (M4) escolhe a largura

### O que o responsável pelo projeto precisa decidir (Tese 121)

1. Qual largura, dado o F̄ real do keeper (M4) —
   BT6, BT9 ou BT15?
2. A promessa aceita desvio médio ~7,3% e fração
   vencendo menor em troca de 10–11 chamadas
   (BT15), ou não?

Decidir junto com a T26, T36, T90, T91, T92, T93,
T94, T95, T96, T97, T98, T99, T100, T101, T102,
T103, T104, T105, T106, T107, T108, T109, T110,
T111, T112, T113, T114, T115, T116, T117, T118,
T119, T120 e o pacote §10.

## Tese 122 — Teto diferente de 20% nas larguras extremas (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T122_teto-extremos.md`;
números de `simulation/sim_t122_teto_extremos.py`
(self-checks OK, semente fixa 122), cenário 135 cruza
os mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T121: pares BT6D15, BT6D25,
BT9D20 (âncora), BT15D15, BT15D25 e BT18D25 em
parcial, A75 só-teto e Q75B em toda chamada, sob
gas LIN/QUAD a F̄ ∈ {10; 50} US$/chamada,
c = 10 bps, GEOM, MIN25 e FIXO (média 30), em
2.000 caminhos AR(1) de 90 dias por forma. O p90
do desvio máximo segue o teto (14,9–15,0% do NAV
nos pares D15, 19,8–19,9% no BT9D20, 23,7–24,8%
nos D25 com A75); teto apertado não resgata a
banda larga (BT15D15A75 perde da âncora BT9D20A75
em NAV mediano em 11 de 12 células e em fração
vencendo o L1 em todas, com desvio médio maior);
teto folgado na banda larga (BT15D25/BT18D25) só
ganha NAV mediano a F̄ = 50 nas 6 células,
pagando p90 de 24,8%, desvio médio de 7,9–8,9%
e fração vencendo menor; BT6D15 compra a
promessa mais forte e perde NAV a F̄ = 50 nas 6
células.

### Recomendação: banda, teto e dose não se substituem — candidato segue BT9D20A75/Q75B; par extremo só com promessa declarada e F̄ real cotado (M4)

### O que o responsável pelo projeto precisa decidir (Tese 122)

1. A promessa declarada é p90 ≤ 15%, ~20% ou
   ~25% do NAV — e ela vale o NAV/confiabilidade
   que cada par extremo cobra?
2. Qual par (banda, teto), dado o F̄ real do
   keeper (M4)?

Decidir junto com a T26, T36, T90, T91, T92, T93,
T94, T95, T96, T97, T98, T99, T100, T101, T102,
T103, T104, T105, T106, T107, T108, T109, T110,
T111, T112, T113, T114, T115, T116, T117, T118,
T119, T120, T121 e o pacote §10.

## Tese 123 — Resíduo adaptativo também na banda (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T123_residuo-na-banda.md`;
números de `simulation/sim_t123_residuo_banda.py`
(self-checks OK, semente fixa 123), cenário 136 cruza
os mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T122: pares BT6D20, BT9D20
(âncora) e BT15D20 em parcial, A75 só-teto, Q75B
em toda chamada e A50B/A75B/A100B (resíduo-alvo
de 50%/75%/100% da banda em toda chamada, A75
mantido no teto), sob gas LIN/QUAD a F̄ ∈ {10; 50}
US$/chamada, c = 10 bps, GEOM, MIN25 e FIXO
(média 30), em 2.000 caminhos AR(1) de 90 dias
por forma. No BT9 o A75B empata com o Q75B em
NAV mediano (−US$ 132 a +US$ 121, ganha 7 de 12
células) com US$ 0,4–1,6 mil menos giro, mesmas
15 chamadas e fração vencendo o L1 ligeiramente
pior; o A50B compra fração vencendo em 10 de 12
e perde NAV mediano nas 12; o A100B compra a
maior parte do ganho de confiabilidade barato;
no BT15 o A100B é exatamente o A75 (alvo de 15%
do NAV = alvo do teto) e o A75B é fraco demais.

### Recomendação: forma da dose empata no BT9 — candidato ganha forma equivalente BT9D20A75B ≈ Q75B; escolher pela promessa declarada (resíduo ≤ 6,75% do NAV × λ ≥ 0,75)

### O que o responsável pelo projeto precisa decidir (Tese 123)

1. A promessa declarada é resíduo pós-chamada
   ≤ 6,75% do NAV (A75B) ou piso de λ (Q75B)?
2. Alvo como fração da banda ou absoluto em %
   do NAV, dado que no BT15 os dois divergem?

Decidir junto com a T26, T36, T90, T91, T92, T93,
T94, T95, T96, T97, T98, T99, T100, T101, T102,
T103, T104, T105, T106, T107, T108, T109, T110,
T111, T112, T113, T114, T115, T116, T117, T118,
T119, T120, T121, T122 e o pacote §10.

## Tese 124 — Alvo absoluto de resíduo, desacoplado da banda (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T124_residuo-absoluto.md`;
números de `simulation/sim_t124_residuo_absoluto.py`
(self-checks OK, semente fixa 124), cenário 137 cruza
os mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T123: pares BT6D20, BT9D20
(âncora) e BT15D20 em parcial, A75 só-teto, Q75B,
A75B (fração da banda) e U45/U675/U90 (resíduo-alvo
absoluto de 4,5%/6,75%/9,0% do NAV em toda chamada,
A75 mantido no teto), sob gas LIN/QUAD a F̄ ∈ {10; 50}
US$/chamada, c = 10 bps, GEOM, MIN25 e FIXO
(média 30), em 2.000 caminhos AR(1) de 90 dias
por forma. Identidades exatas: BT6D20U45 = A75B e
BT9D20U675 = A75B. No BT15 o U675 resgata a dose
(fração vencendo o L1 ganha 11 de 12 contra o A75B,
desvio médio 0,27–0,31 ponto menor, giro
US$ 4,5–6,8 mil maior, NAV ambíguo) mas não a
banda (perde da âncora BT9D20U675 em fração
vencendo nas 12 células — frequência de gatilho
manda); no BT6 o U675 barateia a superdose da
fração da banda (NAV ganha 11 de 12, giro
US$ 2,1–3,0 mil menor, confiabilidade levemente
pior); p90 imóvel em 19,8–19,9% do NAV.

### Recomendação: declarar a promessa em % do NAV (resíduo ≤ 6,75%) — candidato BT9D20U675 ≈ A75B ≈ Q75B; largura segue decisão do F real (M4)

### O que o responsável pelo projeto precisa decidir (Tese 124)

1. A promessa declarada é resíduo pós-chamada
   ≤ 6,75% do NAV (U675) ou piso de λ (Q75B)?
2. Qual largura, dado que nem a dose forte
   resgata a confiabilidade da banda larga?

Decidir junto com a T26, T36, T90, T91, T92, T93,
T94, T95, T96, T97, T98, T99, T100, T101, T102,
T103, T104, T105, T106, T107, T108, T109, T110,
T111, T112, T113, T114, T115, T116, T117, T118,
T119, T120, T121, T122, T123 e o pacote §10.

## Tese 125 — Alvo absoluto só no teto, e escalonado (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T125_residuo-absoluto-no-teto.md`;
números de `simulation/sim_t125_residuo_absoluto_teto.py`
(self-checks OK, semente fixa 125), cenário 138 cruza
os mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T124: pares BT6D20, BT9D20
(âncora) e BT15D20 em parcial, A75 só-teto, U675 em
toda chamada, UT675/UT45 (alvo absoluto de
6,75%/4,5% do NAV só na chamada de teto) e U90T45
(escalonado 9,0% banda / 4,5% teto), sob gas
LIN/QUAD a F̄ ∈ {10; 50} US$/chamada, c = 10 bps,
GEOM, MIN25 e FIXO (média 30), em 2.000 caminhos
AR(1) de 90 dias por forma. A dose só importa no
teto: UT675 é exatamente igual ao U675 no BT15
(15 de 15 células) e fica a no máximo US$ 16,20 de
NAV mediano no BT9; o escalonado U90T45 colapsa no
UT45 (exato no BT9/BT15); o UT45 ganha fração
vencendo o L1 do U675 em 10–11 de 12 células por
largura, pagando US$ 1,1–3,8 mil de giro; p90
imóvel em 19,8% do NAV.

### Recomendação: declarar a promessa só no teto (resíduo ≤ 6,75% ou 4,5% ali) — candidato BT9D20UT45/UT675 ≈ U675; sem degrau de banda nem escalonamento

### O que o responsável pelo projeto precisa decidir (Tese 125)

1. O alvo no teto é 4,5% (mais giro, mais
   confiabilidade) ou 6,75% do NAV?
2. Qual largura, dado que nem a dose forte no
   teto resgata a confiabilidade da banda larga?

Decidir junto com a T26, T36, T90, T91, T92, T93,
T94, T95, T96, T97, T98, T99, T100, T101, T102,
T103, T104, T105, T106, T107, T108, T109, T110,
T111, T112, T113, T114, T115, T116, T117, T118,
T119, T120, T121, T122, T123, T124 e o pacote §10.

## Tese 126 — Teto diferente de 20% com alvo absoluto só no teto (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T126_teto-alvo-absoluto.md`;
números de `simulation/sim_t126_teto_alvo_absoluto.py`
(self-checks OK, semente fixa 126), cenário 139 cruza
os mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T125: pares BT9D15, BT9D20
(âncora), BT9D25, BT6D15 e BT15D25 em parcial, A75
só-teto (alvo de 75% do teto) e UT675/UT45 (alvo
absoluto de 6,75%/4,5% do NAV só na chamada de
teto), sob gas LIN/QUAD a F̄ ∈ {10; 50}
US$/chamada, c = 10 bps, GEOM, MIN25 e FIXO (média
30), em 2.000 caminhos AR(1) de 90 dias por forma.
O teto manda no teto da promessa (p90 do desvio
máximo 14,9%/19,8%/24,6–24,7% do NAV em
D15/D20/D25, UT675 e A75 iguais) e a dose manda na
confiabilidade (UT675 ganha fração vencendo o L1
do A75 em 10–12 de 12 células por par); BT9D15UT675
ganha fração vencendo nas 12 células contra a
âncora e perde NAV mediano nas 12; BT9D25 perde
fração nas 12 e nem o UT45 resgata.

### Recomendação: declarar os dois números da promessa (teto = pior desvio; alvo absoluto no disparo = confiabilidade) — candidato segue BT9D20UT45/UT675; D15 só com promessa p90 ≤ 15% declarada, D25 só com promessa explicitamente mais fraca

### O que o responsável pelo projeto precisa decidir (Tese 126)

1. A promessa declara p90 de desvio máximo de 15%,
   20% ou 25% do NAV — sabendo que D15 custa NAV
   mediano nas 12 células e D25 perde confiabilidade
   nas 12, sem resgate por dose?
2. O alvo absoluto no disparo é 4,5% ou 6,75% do
   NAV (pergunta da T125, agora separada do teto)?

Decidir junto com a T26, T36, T90, T91, T92, T93,
T94, T95, T96, T97, T98, T99, T100, T101, T102,
T103, T104, T105, T106, T107, T108, T109, T110,
T111, T112, T113, T114, T115, T116, T117, T118,
T119, T120, T121, T122, T123, T124, T125 e o
pacote §10.

## Tese 127 — Custo proporcional c fora de 10 bps (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T127_custo-proporcional.md`;
números de `simulation/sim_t127_custo_proporcional.py`
(self-checks OK, semente fixa 127), cenário 140 cruza
os mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T126: pares BT9D15, BT9D20
(âncora), BT9D25, BT6D15 e BT15D25 em parcial e
UT675, UT45 nos pares BT9D20/BT9D25 e A75 no BT9D20,
sob gas LIN/QUAD a F̄ ∈ {10; 50} US$/chamada,
c ∈ {5; 10; 20; 40} bps, GEOM, MIN25 e FIXO (média
30), em 2.000 caminhos AR(1) de 90 dias por forma.
Nenhum ranking de teto/dose inverte entre 5 e
40 bps: D15 ganha fração vencendo o L1 (11–12/12
por c) e perde NAV mediano (0–1/12), D25 perde
fração nas 12 células em todo c mesmo com UT45,
UT45 perde NAV 12/12 e ganha fração 7–9/12 contra
UT675, e o p90 do desvio máximo é imóvel em c
(14,9%/19,8%/24,7% do NAV). As diferenças de giro
entre vizinhos valem US$ 10–43 mesmo a 40 bps. Onde
c manda é banda × L1 diário: a vantagem mediana da
âncora sobre o L1 sobe de US$ 2.630 (5 bps) para
US$ 3.474 (40 bps).

### Recomendação: escolher teto/dose sem esperar a cotação de c da venue (M4) — c precifica banda × diário e o arrasto absoluto, não o ranking; candidato segue BT9D20UT45/UT675

### O que o responsável pelo projeto precisa decidir (Tese 127)

1. A cotação de c da venue (M4) sai da lista de
   pré-requisitos para escolher teto/dose, ficando
   só como insumo de viabilidade/arrasto absoluto?
2. Se c real vier acima de 40 bps ou superlinear no
   tamanho (impacto), reabrir a grade antes de
   fixar a dose?

Decidir junto com a T26, T36, T90, T91, T92, T93,
T94, T95, T96, T97, T98, T99, T100, T101, T102,
T103, T104, T105, T106, T107, T108, T109, T110,
T111, T112, T113, T114, T115, T116, T117, T118,
T119, T120, T121, T122, T123, T124, T125, T126 e o
pacote §10.

## Tese 128 — Impacto superlinear no tamanho do trade (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T128_impacto-superlinear.md`;
números de `simulation/sim_t128_impacto_superlinear.py`
(self-checks OK, semente fixa 128), cenário 141 cruza
os mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T127: pares BT9D15, BT9D20
(âncora), BT9D25, BT6D15 e BT15D25 em parcial e
UT675, UT45 nos pares BT9D20/BT9D25 e A75 no BT9D20,
sob gas LIN/QUAD a F̄ ∈ {10; 50} US$/chamada,
c = 10 bps linear mais impacto quadrático
γ·trade²/NAV, γ ∈ {0; 0,01; 0,04; 0,08} (0/10/40/80
bps extras num trade de 10% do NAV), GEOM, MIN25 e
FIXO (média 30), em 2.000 caminhos AR(1) de 90 dias
por forma. O ranking de teto não inverte e o
apertado melhora (D15 ganha fração vencendo o L1
11/12 células a γ = 0 e 12/12 a γ ≥ 0,04, perdendo
NAV mediano; D25 perde fração nas 12 em todo γ;
p90 do desvio máximo imóvel em γ:
14,9%/19,8%/24,7% do NAV), mas a dose forte erode:
UT45 contra UT675 ganha fração vencendo em 8/12
células a γ = 0 e só 2/12 a γ = 0,08, NAV mediano
5/12 → 0/12; o A75 (dose fraca) empata a fração
6/12 a γ = 0,08. Quadrático premia fracionar e taxa
o trade grande do disparo.

### Recomendação: dose condicional ao impacto cotado (M4) — UT45 só sob impacto fraco (γ ≲ 0,01), UT675 sob impacto forte; teto D15/D20 pela promessa declarada, como na T126

### O que o responsável pelo projeto precisa decidir (Tese 128)

1. A curva de impacto da venue (M4) entra nos
   pré-requisitos da dose (não do teto), com UT45
   condicionado a impacto fraco?
2. A execução pode fracionar a chamada do disparo
   no tempo (TWAP), cortando o termo quadrático e
   resgatando a dose forte — ou o disparo é trade
   único?

Decidir junto com a T26, T36, T90, T91, T92, T93,
T94, T95, T96, T97, T98, T99, T100, T101, T102,
T103, T104, T105, T106, T107, T108, T109, T110,
T111, T112, T113, T114, T115, T116, T117, T118,
T119, T120, T121, T122, T123, T124, T125, T126,
T127 e o pacote §10.

## Tese 129 — Fracionamento/TWAP dentro da chamada (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T129_fracionamento-twap.md`;
números de `simulation/sim_t129_fracionamento_twap.py`
(self-checks OK, semente fixa 129), cenário 142 cruza
os mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T128: pares BT9D15, BT9D20
(âncora) e BT9D25 em UT675, UT45 nos pares
BT9D20/BT9D25 e A75 no BT9D20, sob gas LIN/QUAD a
F̄ ∈ {10; 50} US$/chamada, c = 10 bps linear mais
impacto quadrático γ·trade²/NAV, γ ∈ {0,01; 0,04;
0,08}, trade de cada chamada fatiado em
n ∈ {1; 2; 4; 8} fatias iguais (termo quadrático
cortado por n), GEOM, MIN25 e FIXO (média 30), em
2.000 caminhos AR(1) de 90 dias por forma. Fatiar
resgata a dose forte na razão γ/n: a γ = 0,08 o UT45
ganha fração vencendo o L1 em 1/12 células a n = 1,
9/12 a n = 4 e 10/12 a n = 8 (NAV mediano 0/12 →
5/12), reproduzindo (γ = 0,01, n = 1); o equilíbrio
s* por fatia extra é alto na banda (âncora γ = 0,08,
n = 4: US$ 36,06, economia mediana US$ 1.623/90
dias) e baixo no diário (L1 n = 4: US$ 8,40, com 90
chamadas); teto não se move (D15 fração 12/12, D25
0/12, p90 imóvel 14,9%/19,8%/24,7% do NAV).

### Recomendação: UT45 com TWAP n ≥ 4 se a ordem extra custar menos que s* (cotar s e a curva de impacto juntos, M4); sem TWAP barato vale a T128 (UT675 sob impacto forte); teto D15/D20 pela promessa declarada

### O que o responsável pelo projeto precisa decidir (Tese 129)

1. A venue da Fase 2 oferece fracionamento/TWAP com
   custo por ordem extra abaixo de s* (~US$ 36 a
   n = 4 sob γ = 0,08; ~US$ 18 sob γ = 0,04) — ou
   cada fatia é transação on-chain a F̄, caso em que
   não paga?
2. O hedge parcial durante o TWAP (desvio aberto
   entre fatias, preço andando) é aceitável no
   disparo do teto, ou o disparo exige trade único?

Decidir junto com a T26, T36, T90, T91, T92, T93,
T94, T95, T96, T97, T98, T99, T100, T101, T102,
T103, T104, T105, T106, T107, T108, T109, T110,
T111, T112, T113, T114, T115, T116, T117, T118,
T119, T120, T121, T122, T123, T124, T125, T126,
T127, T128 e o pacote §10.

## Tese 130 — Impacto permanente vs. temporário (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T130_impacto-permanente.md`;
números de `simulation/sim_t130_impacto_permanente.py`
(self-checks OK, semente fixa 130), cenário 143 cruza
os mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T129: pares BT9D15, BT9D20
(âncora) e BT9D25 em UT675, UT45 nos pares
BT9D20/BT9D25 e A75 no BT9D20, sob gas LIN/QUAD a
F̄ ∈ {10; 50} US$/chamada, c = 10 bps linear mais
impacto quadrático γ = 0,08 com fração permanente
p ∈ {0; 0,25; 0,50; 0,75; 1} e n ∈ {1; 4; 8}
fatias (γ efetivo γ·(p + (1−p)/n)), GEOM, MIN25 e
FIXO (média 30), em 2.000 caminhos AR(1) de 90 dias
por forma. A economia de fatiar escala com (1−p):
âncora n = 4 economiza US$ 1.709 (p = 0, s* =
US$ 38,26/fatia extra) → US$ 873 (p = 0,5, s* =
US$ 19,41) → US$ 0 (p = 1), e o L1 segue uma ordem
abaixo. Correção à T129: com semente nova e p = 0, o
resgate da dose forte não replica (UT45 fração
vencendo o L1 4/12 células a n = 4 e 6/12 a n = 8,
contra 9–10/12 na T129; diferenças medianas ~0) —
fatiar paga como economia de custo para qualquer
dose, não como licença para o UT45. Teto imóvel
(D15 fração 12/12, D25 0/12, p90 14,9%/19,8%/24,7%
do NAV).

### Recomendação: BT9D20UT675 com TWAP n = 4 se s < s*·(1−p) (cotar p junto com s e γ, M4); UT45 só com evidência fora do ruído (mais sementes ou M9); teto D15/D20 pela promessa declarada

### O que o responsável pelo projeto precisa decidir (Tese 130)

1. A cotação da venue (M4) inclui a decomposição
   permanente/temporária do impacto (p), sem a qual
   o orçamento de TWAP da T129 superestima na razão
   1/(1−p)?
2. A dose forte UT45 sai do candidato até haver
   evidência entre sementes/série real, ficando o
   TWAP como economia de custo do UT675?

Decidir junto com a T26, T36, T90, T91, T92, T93,
T94, T95, T96, T97, T98, T99, T100, T101, T102,
T103, T104, T105, T106, T107, T108, T109, T110,
T111, T112, T113, T114, T115, T116, T117, T118,
T119, T120, T121, T122, T123, T124, T125, T126,
T127, T128, T129 e o pacote §10.

## Tese 131 — Impacto raiz-quadrada/Almgren (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T131_impacto-raiz-quadrada.md`;
números de `simulation/sim_t131_impacto_raiz.py`
(self-checks OK, semente fixa 131), cenário 144 cruza
os mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T130: pares BT9D15, BT9D20
(âncora) e BT9D25 em UT675, UT45 nos pares
BT9D20/BT9D25 e A75 no BT9D20, sob gas LIN/QUAD a
F̄ ∈ {10; 50} US$/chamada, c = 10 bps linear mais
impacto QUAD (γ·trade²/NAV) ou RAIZ/Almgren
(κ·NAV·(|trade|/NAV)^1,5) casados num trade de 10%
do NAV, γ-equivalente ∈ {0,04; 0,08}, n ∈ {1; 4; 8}
fatias (fatiar corta QUAD por n, RAIZ por √n),
GEOM, MIN25 e FIXO (média 30), em 2.000 caminhos
AR(1) de 90 dias por forma. O trade típico da
âncora (~13,3% do NAV) fica acima do casamento e o
do L1 (~5,2%) abaixo: a raiz barateia a banda
(arrasto mediano US$ 2.629 contra US$ 3.113 a
γ-eq = 0,08, n = 1) e alarga sua vantagem mediana
sobre o diário (US$ 4.467 contra US$ 3.979), mas
fatiar paga ~metade do orçamento quadrático
(âncora n = 4: economia US$ 906, s* = US$
20,13/fatia extra, contra US$ 1.716/US$ 38,12) —
antes do desconto (1−p) da T130. UT45 segue abaixo
da âncora em NAV mediano nas duas formas, com
contagem de células oscilando no ruído. Teto imóvel
(D15 fração 11–12/12, D25 0/12, p90
14,9%/19,8%/24,7% do NAV).

### Recomendação: BT9D20UT675 segue (sob Almgren a banda ganha margem); orçamento de TWAP ~metade do quadrático — cotar a curva inteira (forma, nível, p, s) na venue (M4); UT45 fora até evidência fora do ruído; teto D15/D20 pela promessa declarada

### O que o responsável pelo projeto precisa decidir (Tese 131)

1. A cotação da venue (M4) traz a curva de impacto
   inteira (forma/expoente, nível, decomposição
   permanente p da T130 e custo s por ordem), sem a
   qual cada simplificação infla o orçamento de
   TWAP na mesma direção?
2. O ponto de casamento da grade (trade de 10% do
   NAV) é aceitável como régua de comparação, ou a
   decisão espera a curva cotada para fixar nível e
   forma juntos?

Decidir junto com a T26, T36, T90, T91, T92, T93,
T94, T95, T96, T97, T98, T99, T100, T101, T102,
T103, T104, T105, T106, T107, T108, T109, T110,
T111, T112, T113, T114, T115, T116, T117, T118,
T119, T120, T121, T122, T123, T124, T125, T126,
T127, T128, T129, T130 e o pacote §10.

## Tese 132 — Ponto de casamento do impacto raiz (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T132_casamento-raiz.md`;
números de `simulation/sim_t132_casamento_raiz.py`
(self-checks OK, semente fixa 132), cenário 145 cruza
os mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T131: pares BT9D15, BT9D20
(âncora) e BT9D25 em UT675, UT45 nos pares
BT9D20/BT9D25 e A75 no BT9D20, sob gas LIN/QUAD a
F̄ ∈ {10; 50} US$/chamada, c = 10 bps linear mais
impacto quadrático ou raiz/Almgren casada com a
quadrática em m ∈ {5%; 10%; 20%} do NAV
(κ = γ·√m), γ-eq = 0,08, n ∈ {1; 4; 8} fatias,
GEOM, MIN25 e FIXO (média 30), em 2.000 caminhos
AR(1) de 90 dias por forma. A vantagem mediana da
âncora sobre o L1 a n = 1 cresce com m (US$ 3.765
quadrática, US$ 3.860 R05, US$ 4.237 R10, US$
4.785 R20) — a leitura da T131 não era artefato do
casamento a 10%; o orçamento de TWAP escala com √m
e segue abaixo do quadrático (âncora n = 4: s* US$
12,86/18,61/26,02 contra US$ 35,03), antes do
desconto (1−p) da T130. Identidade exata no CSV:
R20 n = 4 ≡ R05 n = 1. UT45 sem separação robusta
em nenhum m. Teto imóvel (D15 fração 12/12, D25
0/12, p90 14,9%/24,7% do NAV).

### Recomendação: BT9D20UT675 segue — nenhuma calibração razoável da raiz resgata o diário nem a dose forte; orçamento de TWAP ∝ √m abaixo do quadrático, cotar a curva inteira na venue (M4); teto D15/D20 pela promessa declarada

### O que o responsável pelo projeto precisa decidir (Tese 132)

1. A cotação da venue (M4) traz a curva de impacto
   inteira (forma/expoente, nível, decomposição
   permanente p da T130 e custo s por ordem), sem a
   qual o s* aplicável fica entre ~US$ 13 e ~US$ 35
   conforme a calibração?
2. Aceita fechar a ressalva do ponto de casamento
   da T131 com esta grade (m de 5% a 20%), ou a
   decisão espera a curva cotada?

Decidir junto com a T26, T36, T90, T91, T92, T93,
T94, T95, T96, T97, T98, T99, T100, T101, T102,
T103, T104, T105, T106, T107, T108, T109, T110,
T111, T112, T113, T114, T115, T116, T117, T118,
T119, T120, T121, T122, T123, T124, T125, T126,
T127, T128, T129, T130, T131 e o pacote §10.

## Tese 133 — Expoente do impacto entre 3/2 e 2 (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T133_expoente-impacto.md`;
números de `simulation/sim_t133_expoente_impacto.py`
(self-checks OK, semente fixa 133), cenário 146 cruza
os mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T132: pares BT9D15, BT9D20
(âncora) e BT9D25 em UT675, UT45 nos pares
BT9D20/BT9D25 e A75 no BT9D20, sob gas LIN/QUAD a
F̄ ∈ {10; 50} US$/chamada, c = 10 bps linear mais
impacto γ·m^(2−α)·NAV·x^α com α ∈ {1,5; 1,75; 2,0}
(A150/A175/A200) casado com a quadrática a
m = 10% do NAV, γ-eq = 0,08, n ∈ {1; 4; 8} fatias,
GEOM, MIN25 e FIXO (média 30), em 2.000 caminhos
AR(1) de 90 dias por forma. A vantagem mediana da
âncora sobre o L1 a n = 1 estreita com α (US$ 4.574
A150, US$ 4.262 A175, US$ 4.135 A200) mas segue
larga — interpolação monótona sem inversão; o
orçamento de TWAP sobe com α (âncora n = 4: s* US$
19,62/30,04/39,82), antes do desconto (1−p) da
T130. UT45 abaixo da âncora em NAV mediano nos
três α (−US$ 123 a −US$ 178). Teto imóvel (D15
fração 12/12, D25 0/12, p90 14,9%/24,7% do NAV).

### Recomendação: BT9D20UT675 segue — nenhum expoente entre 3/2 e 2 resgata o diário nem a dose forte; orçamento de TWAP sobe com α, cotar a curva inteira na venue (M4); teto D15/D20 pela promessa declarada

### O que o responsável pelo projeto precisa decidir (Tese 133)

1. A cotação da venue (M4) traz a curva de impacto
   inteira (expoente α, nível, decomposição
   permanente p da T130 e custo s por ordem), sem a
   qual o s* aplicável fica entre ~US$ 20 e ~US$ 40
   conforme α?
2. Aceita fechar a ressalva do expoente da T132 com
   esta grade (α de 3/2 a 2 a m = 10%), ou a
   decisão espera a curva cotada?

Decidir junto com a T26, T36, T90, T91, T92, T93,
T94, T95, T96, T97, T98, T99, T100, T101, T102,
T103, T104, T105, T106, T107, T108, T109, T110,
T111, T112, T113, T114, T115, T116, T117, T118,
T119, T120, T121, T122, T123, T124, T125, T126,
T127, T128, T129, T130, T131, T132 e o pacote §10.

## Tese 134 — Impacto permanente sob expoente α < 2 (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T134_permanente-expoente.md`;
números de `simulation/sim_t134_permanente_expoente.py`
(self-checks OK, semente fixa 134), cenário 147 cruza
os mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T133 (a T130 mediu p só a α = 2;
a T133 mediu α sem p): pares BT9D15, BT9D20
(âncora) e BT9D25 em UT675, UT45 nos pares
BT9D20/BT9D25 e A75 no BT9D20, sob gas LIN/QUAD a
F̄ ∈ {10; 50} US$/chamada, c = 10 bps linear mais
impacto γ·m^(2−α)·NAV·x^α·(p + (1−p)/n^(α−1)) com
α ∈ {1,5; 1,75} (A150/A175), p ∈ {0; 0,5; 1}
(P00/P50/P100) casado com a quadrática a
m = 10% do NAV, γ-eq = 0,08, n ∈ {1; 4; 8} fatias
(células redundantes não simuladas: n = 1 qualquer
p e p = 1 qualquer n são identidades), GEOM, MIN25
e FIXO (média 30), em 2.000 caminhos AR(1) de
90 dias por forma. O desconto (1−p) compõe com α:
s* da âncora a n = 4 cai de US$ 19,86 para 10,71
(A150) e de US$ 30,67 para 16,51 (A175) a p = 0,5,
zero a p = 1; razão s*(p = 0,5)/s*(p = 0) por
célula com mediana 0,53–0,54, perto do 0,5 da
fórmula. Vantagem da âncora sobre o L1 a n = 1
independente de p (US$ 4.343 A150, US$ 4.090
A175). UT45 abaixo da âncora em todo p. Teto
imóvel (D15 fração 12/12, D25 0/12, p90
14,9%/24,7% do NAV).

### Recomendação: BT9D20UT675 segue — o orçamento de TWAP é s*(α, n)·(1−p) também sob α < 2; nenhum cruzamento α × p resgata o diário nem a dose forte; cotar a curva inteira na venue (M4); teto D15/D20 pela promessa declarada

### O que o responsável pelo projeto precisa decidir (Tese 134)

1. A cotação da venue (M4) traz a curva de impacto
   inteira (expoente α, nível, decomposição
   permanente p e custo s por ordem), sem a qual o
   s* aplicável fica entre ~US$ 11 e ~US$ 31
   conforme α e p?
2. Aceita fechar a ressalva p × α da T133 com esta
   grade (α de 1,5 a 1,75, p de 0 a 1, m = 10%),
   ou a decisão espera a curva cotada?

Decidir junto com a T26, T36, T90, T91, T92, T93,
T94, T95, T96, T97, T98, T99, T100, T101, T102,
T103, T104, T105, T106, T107, T108, T109, T110,
T111, T112, T113, T114, T115, T116, T117, T118,
T119, T120, T121, T122, T123, T124, T125, T126,
T127, T128, T129, T130, T131, T132, T133 e o
pacote §10.

## Tese 135 — p fino (0,25/0,75) sob expoente α < 2 (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T135_p-fino.md`; números de
`simulation/sim_t135_p_fino.py` (self-checks OK,
semente fixa 135), cenário 148 cruza os mesmos
números. Nada aplicado ao contrato.

Fecha a ressalva da T134 (p fino fora da grade):
pares BT9D15, BT9D20 (âncora) e BT9D25 em UT675,
UT45 nos pares BT9D20/BT9D25 e A75 no BT9D20, sob
gas LIN/QUAD a F̄ ∈ {10; 50} US$/chamada, c = 10 bps
linear mais impacto
γ·m^(2−α)·NAV·x^α·(p + (1−p)/n^(α−1)) com
α ∈ {1,5; 1,75} (A150/A175), p ∈ {0; 0,25; 0,5; 0,75}
(P00/P25/P50/P75) casado com a quadrática a
m = 10% do NAV, γ-eq = 0,08, n ∈ {1; 4; 8} fatias
(células redundantes não simuladas), GEOM, MIN25 e
FIXO (média 30), em 2.000 caminhos AR(1) de 90 dias
por forma. Sem curvatura: a razão s*(p)/s*(0) segue
(1−p) nos quartos (âncora n = 4, medianas
0,72/0,49/0,25 A150 e 0,72/0,47/0,24 A175 contra
0,75/0,50/0,25 previstos; s* de US$ 18,46 para
13,33/9,00/4,51 A150 e de US$ 27,53 para
19,92/12,29/5,93 A175). Vantagem da âncora sobre o
L1 a n = 1 de US$ 4.266/4.054. UT45 sem separação
(diferença mediana −US$ 77 a +US$ 5 nas 18
combinações; a T134 achou −247 a −171 — oscilação
entre sementes maior que o efeito). Teto imóvel
(D15 fração 12/12, D25 0/12, p90 14,9%/24,7% do
NAV).

### Recomendação: BT9D20UT675 segue — orçamento de TWAP s*(α, n)·(1−p) linear em todo p medido, interpolar em (1−p) é seguro dentro do ruído; nenhum p fino resgata o diário nem separa a dose forte; cotar a curva inteira na venue (M4); teto D15/D20 pela promessa declarada

### O que o responsável pelo projeto precisa decidir (Tese 135)

1. A cotação da venue (M4) traz a curva de impacto
   inteira (expoente α, nível, decomposição
   permanente p e custo s por ordem), sem a qual o
   s* aplicável fica entre ~US$ 5 e ~US$ 28
   conforme α e p?
2. Aceita fechar a ressalva do p fino da T134 com
   esta grade (α de 1,5 a 1,75, p em quartos,
   m = 10%), ou a decisão espera a curva cotada?

Decidir junto com a T26, T36, T90, T91, T92, T93,
T94, T95, T96, T97, T98, T99, T100, T101, T102,
T103, T104, T105, T106, T107, T108, T109, T110,
T111, T112, T113, T114, T115, T116, T117, T118,
T119, T120, T121, T122, T123, T124, T125, T126,
T127, T128, T129, T130, T131, T132, T133, T134 e o
pacote §10.

## Tese 136 — ponto de casamento m sob expoente α < 2 (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T136_casamento-alfa.md`;
números de `simulation/sim_t136_casamento_alfa.py`
(self-checks OK, semente fixa 136), cenário 149
cruza os mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T135 (m ≠ 10% com α ≠ 3/2 fora
da grade): pares BT9D15, BT9D20 (âncora) e BT9D25
em UT675, UT45 nos pares BT9D20/BT9D25 e A75 no
BT9D20, sob gas LIN/QUAD a F̄ ∈ {10; 50}
US$/chamada, c = 10 bps linear mais impacto
γ·m^(2−α)·NAV·x^α·(p + (1−p)/n^(α−1)) com
α ∈ {1,5; 1,75} (A150/A175), m ∈ {5%; 10%; 20%} do
NAV (M05/M10/M20), p ∈ {0; 0,5} (P00/P50), γ-eq =
0,08, n ∈ {1; 4} fatias (células redundantes não
simuladas), GEOM, MIN25 e FIXO (média 30), em 2.000
caminhos AR(1) de 90 dias por forma. A razão
s*(m)/s*(10%) segue (m/0,10)^(2−α) nos dois α
(âncora n = 4, p = 0: medianas 0,68/1,44 A150 e
0,81/1,22 A175 contra 0,71/1,41 e 0,84/1,19
previstos; s* de US$ 13,29 para 20,03 e 27,38 A150
e de 22,34 para 28,14 e 34,02 A175). Vantagem da
âncora sobre o L1 cresce com m (US$ 4.072 → 4.929
A150; US$ 4.045 → 4.274 A175). UT45 sem separação
(diferença mediana −US$ 87 a +US$ 102 nas 18
combinações — sinal trocado entre as sementes 134,
135 e 136). Teto imóvel (D15 fração 216/216, D25
0/216, p90 14,9%/24,7% do NAV).

### Recomendação: BT9D20UT675 segue — orçamento de TWAP s*(α, n)·(1−p)·(m/0,10)^(2−α), as três escalas compõem sem interação detectável; nenhum m resgata o diário nem separa a dose forte; errar m por 2x erra o s* por ~1,2–1,4x; cotar a curva inteira na venue (M4); teto D15/D20 pela promessa declarada

### O que o responsável pelo projeto precisa decidir (Tese 136)

1. A cotação da venue (M4) traz a curva de impacto
   inteira (expoente α, nível/casamento m,
   decomposição permanente p e custo s por ordem),
   sem a qual o s* aplicável fica entre ~US$ 7 e
   ~US$ 34 conforme α, m e p?
2. Aceita fechar a ressalva do casamento da T135
   com esta grade (α de 1,5 a 1,75, m de 5% a 20%,
   p ∈ {0; 0,5}), ou a decisão espera a curva
   cotada?

Decidir junto com a T26, T36, T90, T91, T92, T93,
T94, T95, T96, T97, T98, T99, T100, T101, T102,
T103, T104, T105, T106, T107, T108, T109, T110,
T111, T112, T113, T114, T115, T116, T117, T118,
T119, T120, T121, T122, T123, T124, T125, T126,
T127, T128, T129, T130, T131, T132, T133, T134,
T135 e o pacote §10.

## Tese 137 — nível γ-eq sob expoente α < 2 (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T137_gamma-alfa.md`;
números de `simulation/sim_t137_gamma_alfa.py`
(self-checks OK, semente fixa 137), cenário 150
cruza os mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T136 (γ-eq ≠ 0,08 sob α < 2
fora da grade): pares BT9D15, BT9D20 (âncora) e
BT9D25 em UT675, UT45 nos pares BT9D20/BT9D25 e
A75 no BT9D20, sob gas LIN/QUAD a F̄ ∈ {10; 50}
US$/chamada, c = 10 bps linear mais impacto
γ·m^(2−α)·NAV·x^α·(p + (1−p)/n^(α−1)) com
α ∈ {1,5; 1,75} (A150/A175), γ-eq ∈ {0,04; 0,08;
0,16} (G04/G08/G16), m = 10% do NAV, p ∈ {0; 0,5}
(P00/P50), n ∈ {1; 4} fatias (células redundantes
não simuladas), GEOM, MIN25 e FIXO (média 30), em
2.000 caminhos AR(1) de 90 dias por forma. A razão
s*(γ)/s*(0,08) segue γ/0,08 nos dois α, levemente
superlinear (âncora n = 4, p = 0: medianas
0,53/2,18 A150 e 0,51/2,13 A175 contra 0,50/2,00
previstos; s* de US$ 9,65 para 17,86 e 38,46 A150
e de 13,74 para 26,25 e 56,38 A175). Vantagem da
âncora sobre o L1 cresce com γ (US$ 3.663 →
5.463 A150; US$ 3.551 → 4.965 A175). UT45
negativo nas 18 combinações nesta semente
(diferença mediana −US$ 245 a −49, pior a G16 —
sinal trocado entre as sementes 134–137). Teto
imóvel (D15 fração 216/216, D25 0/216, p90
14,9%/24,7% do NAV).

### Recomendação: BT9D20UT675 segue — orçamento de TWAP s*(α, n)·(1−p)·(m/0,10)^(2−α)·(γ/0,08), as quatro escalas compõem sem interação detectável além da realimentação de ~10% a γ dobrado; nenhum γ resgata o diário nem separa a dose forte de forma estável; errar γ por 2x erra o s* por ~2,1–2,2x, é a escala que mais importa cotar bem; cotar a curva inteira na venue (M4); teto D15/D20 pela promessa declarada

### O que o responsável pelo projeto precisa decidir (Tese 137)

1. A cotação da venue (M4) traz a curva de impacto
   inteira (expoente α, nível γ e casamento m,
   decomposição permanente p e custo s por ordem),
   sem a qual o s* aplicável fica entre ~US$ 4 e
   ~US$ 56 conforme α, γ e p?
2. Aceita fechar a ressalva do nível γ da T136
   com esta grade (α de 1,5 a 1,75, γ de 0,04 a
   0,16, p ∈ {0; 0,5}), ou a decisão espera a
   curva cotada?

Decidir junto com a T26, T36, T90, T91, T92, T93,
T94, T95, T96, T97, T98, T99, T100, T101, T102,
T103, T104, T105, T106, T107, T108, T109, T110,
T111, T112, T113, T114, T115, T116, T117, T118,
T119, T120, T121, T122, T123, T124, T125, T126,
T127, T128, T129, T130, T131, T132, T133, T134,
T135, T136 e o pacote §10.

## Tese 138 — n = 8 fatias sob expoente α < 2 (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T138_n8-alfa.md`;
números de `simulation/sim_t138_n8_alfa.py`
(self-checks OK, semente fixa 138), cenário 151
cruza os mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T137 (n = 8 fora da grade sob
α < 2): pares BT9D15, BT9D20 (âncora) e BT9D25 em
UT675, UT45 nos pares BT9D20/BT9D25 e A75 no
BT9D20, sob gas LIN/QUAD a F̄ ∈ {10; 50}
US$/chamada, c = 10 bps linear mais impacto
γ·m^(2−α)·NAV·x^α·(p + (1−p)/n^(α−1)) com
α ∈ {1,5; 1,75} (A150/A175), γ-eq = 0,08 (G08),
m = 10% do NAV, p ∈ {0; 0,5} (P00/P50),
n ∈ {1; 4; 8} fatias (células redundantes não
simuladas), GEOM, MIN25 e FIXO (média 30), em
2.000 caminhos AR(1) de 90 dias por forma. A
segunda dobra vale ~1/5 da primeira: s* marginal
de 4→8 com mediana de US$ 4,32/4,71 a p = 0
(A150/A175, 23%/17% do s* médio de 1→4 de
US$ 18,79/27,34) e ~US$ 2,3 a p = 0,5; s* médio
a n = 8 de US$ 10,34/14,20 (p = 0). Vantagem da
âncora sobre o L1 acima de ~US$ 3,1 mil em todo
n. UT45 sem separação (diferença mediana −US$ 11
a +41 nas 10 combinações — sinal trocado entre
as sementes 134–138). Teto imóvel (D15 fração
119/120, D25 0/120, p90 14,9%/24,7% do NAV).

### Recomendação: BT9D20UT675 segue — decidir n ∈ {4; 8} pelo s* marginal (~US$ 4–5 a p = 0, ~US$ 2,3 a p = 0,5), não pela média, que superestima a segunda dobra em ~2,4–3x; orçamento s*(α, n)·(1−p)·(m/0,10)^(2−α)·(γ/0,08) com o termo de n explícito; nenhum n resgata o diário nem separa a dose forte; cotar a curva inteira e o custo s por ordem extra na venue (M4); teto D15/D20 pela promessa declarada

### O que o responsável pelo projeto precisa decidir (Tese 138)

1. A cotação da venue (M4) traz a curva de impacto
   inteira (expoente α, nível γ e casamento m,
   decomposição permanente p e custo s por ordem
   extra), sem a qual nem n ∈ {4; 8} se decide —
   o marginal a bater é ~US$ 4–5 a p = 0?
2. Aceita fechar a ressalva do n = 8 da T137 com
   esta grade (α de 1,5 a 1,75, γ-eq = 0,08,
   p ∈ {0; 0,5}), ou a decisão espera a curva
   cotada?

Decidir junto com a T26, T36, T90, T91, T92, T93,
T94, T95, T96, T97, T98, T99, T100, T101, T102,
T103, T104, T105, T106, T107, T108, T109, T110,
T111, T112, T113, T114, T115, T116, T117, T118,
T119, T120, T121, T122, T123, T124, T125, T126,
T127, T128, T129, T130, T131, T132, T133, T134,
T135, T136, T137 e o pacote §10.

## Tese 139 — n = 16 fatias sob expoente α < 2 (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T139_n16-alfa.md`;
números de `simulation/sim_t139_n16_alfa.py`
(self-checks OK, semente fixa 139), cenário 152
cruza os mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T138 (n = 16 fora da grade sob
α < 2): pares BT9D15, BT9D20 (âncora) e BT9D25 em
UT675, UT45 nos pares BT9D20/BT9D25 e A75 no
BT9D20, sob gas LIN/QUAD a F̄ ∈ {10; 50}
US$/chamada, c = 10 bps linear mais impacto
γ·m^(2−α)·NAV·x^α·(p + (1−p)/n^(α−1)) com
α ∈ {1,5; 1,75} (A150/A175), γ-eq = 0,08 (G08),
m = 10% do NAV, p ∈ {0; 0,5} (P00/P50),
n ∈ {1; 4; 8; 16} fatias (células redundantes não
simuladas), GEOM, MIN25 e FIXO (média 30), em
2.000 caminhos AR(1) de 90 dias por forma. A
terceira dobra vale ~1/3 da segunda: s* marginal
de 8→16 com mediana de US$ 1,52/1,31 a p = 0
(A150/A175, 34%/26% do marginal de 4→8 de
US$ 4,41/5,00) e ~US$ 0,7 a p = 0,5; s* médio
a n = 16 de US$ 5,86/7,70 (p = 0). Vantagem da
âncora sobre o L1 acima de ~US$ 3,0 mil em todo
n. UT45 sem separação robusta (diferença mediana
−US$ 38 a +83 nas 14 combinações — sinal oscilando
entre as sementes 134–139). Teto imóvel (D15
fração 166/168, D25 0/168, p90 14,9%/24,7% do
NAV).

### Recomendação: BT9D20UT675 segue — decidir n ∈ {4; 8; 16} pelo s* marginal de cada dobra (8→16: ~US$ 1,3–1,5 a p = 0, ~US$ 0,7 a p = 0,5), não pela média, que superestima a terceira dobra em ~4–6x; orçamento s*(α, n)·(1−p)·(m/0,10)^(2−α)·(γ/0,08) com o termo de n completo; nenhum n resgata o diário nem separa a dose forte de forma estável; cotar a curva inteira e o custo s por ordem extra na venue (M4); teto D15/D20 pela promessa declarada

### O que o responsável pelo projeto precisa decidir (Tese 139)

1. A cotação da venue (M4) traz a curva de impacto
   inteira (expoente α, nível γ e casamento m,
   decomposição permanente p e custo s por ordem
   extra), sem a qual nem n ∈ {4; 8; 16} se decide
   — o marginal a bater na terceira dobra é só
   ~US$ 1,3–1,5 a p = 0?
2. Aceita fechar a ressalva do n = 16 da T138 com
   esta grade (α de 1,5 a 1,75, γ-eq = 0,08,
   p ∈ {0; 0,5}), ou a decisão espera a curva
   cotada?

Decidir junto com a T26, T36, T90, T91, T92, T93,
T94, T95, T96, T97, T98, T99, T100, T101, T102,
T103, T104, T105, T106, T107, T108, T109, T110,
T111, T112, T113, T114, T115, T116, T117, T118,
T119, T120, T121, T122, T123, T124, T125, T126,
T127, T128, T129, T130, T131, T132, T133, T134,
T135, T136, T137, T138 e o pacote §10.

## Tese 140 — γ fino sob expoente α < 2 (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T140_gamma-fino.md`;
números de `simulation/sim_t140_gamma_fino.py`
(self-checks OK, semente fixa 140), cenário 153
cruza os mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T139 (γ fino 0,02/0,12 fora da
grade sob α < 2): pares BT9D15, BT9D20 (âncora) e
BT9D25 em UT675, UT45 nos pares BT9D20/BT9D25 e A75
no BT9D20, sob gas LIN/QUAD a F̄ ∈ {10; 50}
US$/chamada, c = 10 bps linear mais impacto
γ·m^(2−α)·NAV·x^α·(p + (1−p)/n^(α−1)) com
α ∈ {1,5; 1,75} (A150/A175),
γ-eq ∈ {0,02; 0,04; 0,08; 0,12} (G02/G04/G08/G12),
m = 10% do NAV, p ∈ {0; 0,5} (P00/P50),
n ∈ {1; 4} fatias (células redundantes não
simuladas), GEOM, MIN25 e FIXO (média 30), em
2.000 caminhos AR(1) de 90 dias por forma. A escala
em γ interpola nos pontos finos: razão
s*(γ)/s*(0,08) com mediana 0,28/0,52/1,54 (A150) e
0,27/0,54/1,54 (A175) contra 0,25/0,50/1,50
previstos, o mesmo leve excesso superlinear da
T137; s* da âncora a n = 4, p = 0 de US$ 5,17
(G02) a 28,28 (G12) em A150 e US$ 7,73 a 42,25 em
A175. Vantagem da âncora sobre o L1 acima de
~US$ 3,1 mil mesmo a γ = 0,02. UT45 sem separação
(diferença mediana −US$ 121 a +20 nas 24
combinações, gradiente em γ — sinal oscilando
entre as sementes 134–140). Teto imóvel (D15
fração 279/288, D25 0/288, p90 14,9%/24,7% do
NAV).

### Recomendação: BT9D20UT675 segue — orçamento s*(α, n)·(1−p)·(m/0,10)^(2−α)·(γ/0,08) interpola em γ fino sem degrau (leve excesso superlinear: ~0,28 a γ = 0,02, ~1,54 a γ = 0,12); sob impacto fino o orçamento por fatia extra é pequeno (~US$ 5–8 a γ = 0,02, n = 4, p = 0) e nenhum γ fino resgata o diário nem separa a dose forte de forma estável; cotar a curva inteira e o custo s por ordem extra na venue (M4); teto D15/D20 pela promessa declarada

### O que o responsável pelo projeto precisa decidir (Tese 140)

1. A cotação da venue (M4) traz a curva de impacto
   inteira (expoente α, nível γ e casamento m,
   decomposição permanente p e custo s por ordem
   extra), sem a qual nem o orçamento em γ fino se
   decide — a γ = 0,02 o s* a n = 4 é só
   ~US$ 5–8 a p = 0?
2. Aceita fechar a ressalva do γ fino da T139 com
   esta grade (α de 1,5 a 1,75, γ-eq de 0,02 a
   0,12, p ∈ {0; 0,5}), ou a decisão espera a curva
   cotada?

Decidir junto com a T26, T36, T90, T91, T92, T93,
T94, T95, T96, T97, T98, T99, T100, T101, T102,
T103, T104, T105, T106, T107, T108, T109, T110,
T111, T112, T113, T114, T115, T116, T117, T118,
T119, T120, T121, T122, T123, T124, T125, T126,
T127, T128, T129, T130, T131, T132, T133, T134,
T135, T136, T137, T138, T139 e o pacote §10.

## Tese 141 — n = 32 fatias sob expoente α < 2 (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T141_n32-alfa.md`;
números de `simulation/sim_t141_n32_alfa.py`
(self-checks OK, semente fixa 141), cenário 154
cruza os mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T140 (n = 32 fora da grade sob
α < 2): pares BT9D15, BT9D20 (âncora) e BT9D25 em
UT675, UT45 nos pares BT9D20/BT9D25 e A75 no
BT9D20, sob gas LIN/QUAD a F̄ ∈ {10; 50}
US$/chamada, c = 10 bps linear mais impacto
γ·m^(2−α)·NAV·x^α·(p + (1−p)/n^(α−1)) com
α ∈ {1,5; 1,75} (A150/A175), γ-eq = 0,08 (G08),
m = 10% do NAV, p ∈ {0; 0,5} (P00/P50),
n ∈ {1; 4; 8; 16; 32} fatias (células redundantes
não simuladas), GEOM, MIN25 e FIXO (média 30), em
2.000 caminhos AR(1) de 90 dias por forma. A quarta
dobra vale ~1/3 da terceira por ordem extra — e em
dólares, quase nada: s* marginal de 16→32 com
mediana de US$ 0,52/0,41 a p = 0 (A150/A175, razão
por célula 0,33/0,31 contra o marginal de 8→16) e
US$ 0,27/0,21 a p = 0,5; s* médio a n = 32 de só
US$ 3,08/3,81 a p = 0. Vantagem da âncora sobre o
L1 acima de ~US$ 3,1 mil em todo n. UT45 positivo
nesta semente, mas pequeno (diferença mediana
+US$ 13 a +78 nas 18 combinações, 145/216 células
— sinal oscilando entre as sementes 134–141). Teto
imóvel (D15 fração 216/216, D25 1/216, p90
14,9%/24,7% do NAV).

### Recomendação: BT9D20UT675 segue — a escada de marginais fecha até a quarta dobra (cada dobra ~1/5 a 1/3 da anterior por ordem extra; 16→32 já na casa dos centavos, ~US$ 0,4–0,5 a p = 0), então n ∈ {4; 8; 16} se decide pelo s cotado contra o marginal de cada dobra e n = 32 só se a ordem extra for praticamente grátis; cotar a curva inteira e o custo s por ordem extra na venue (M4); teto D15/D20 pela promessa declarada

### O que o responsável pelo projeto precisa decidir (Tese 141)

1. A cotação da venue (M4) traz a curva de impacto
   inteira (expoente α, nível γ e casamento m,
   decomposição permanente p e custo s por ordem
   extra), sem a qual nem o n se decide — e o s
   cotado fica abaixo de qual marginal da escada
   (4→8 ~US$ 4,3–4,6, 8→16 ~US$ 1,4–1,5,
   16→32 ~US$ 0,4–0,5, a p = 0)?
2. Aceita fechar a ressalva do n = 32 da T140 com
   esta grade (α de 1,5 a 1,75, γ-eq = 0,08,
   p ∈ {0; 0,5}), ou a decisão espera a curva
   cotada?

Decidir junto com a T26, T36, T90, T91, T92, T93,
T94, T95, T96, T97, T98, T99, T100, T101, T102,
T103, T104, T105, T106, T107, T108, T109, T110,
T111, T112, T113, T114, T115, T116, T117, T118,
T119, T120, T121, T122, T123, T124, T125, T126,
T127, T128, T129, T130, T131, T132, T133, T134,
T135, T136, T137, T138, T139, T140 e o pacote §10.

## Tese 142 — interação m × γ sob expoente α < 2 (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T142_interacao-m-gamma.md`;
números de `simulation/sim_t142_interacao_m_gamma.py`
(self-checks OK, semente fixa 142), cenário 155
cruza os mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T141 (m ≠ 10% sob γ ≠ 0,08 fora
da grade): pares BT9D15, BT9D20 (âncora) e BT9D25 em
UT675, UT45 nos pares BT9D20/BT9D25 e A75 no
BT9D20, sob gas LIN/QUAD a F̄ ∈ {10; 50}
US$/chamada, c = 10 bps linear mais impacto
γ·m^(2−α)·NAV·x^α·(p + (1−p)/n^(α−1)) com
α ∈ {1,5; 1,75} (A150/A175), pares (m, γ) nos
quatro cantos (5%, 0,04), (5%, 0,16), (20%, 0,04),
(20%, 0,16) mais a base (10%, 0,08) na mesma
semente, p ∈ {0; 0,5} (P00/P50), n ∈ {1; 4} fatias
(células redundantes não simuladas), GEOM, MIN25 e
FIXO (média 30), em 2.000 caminhos AR(1) de 90 dias
por forma. A multiplicatividade se confirma nos
cantos: razão s*(m,γ)/s*(base) da âncora a n = 4,
p = 0 de 0,35/1,39/0,69/2,76 (A150) e 0,44/1,65/
0,56/2,37 (A175) contra 0,35/1,41/0,71/2,83 e
0,42/1,68/0,59/2,38 previstos pelo produto das
escalas separadas — sem termo de interação
detectável; s* da âncora a p = 0 de US$ 7,29 a
53,74 (A150) e US$ 12,59 a 68,34 (A175) do canto
barato ao caro. Vantagem da âncora sobre o L1 acima
de ~US$ 3,0 mil em todos os cantos. UT45 negativo
nesta semente (diferença mediana −US$ 341 a −7 nas
30 combinações, 108/360 células — sinal oscilando
entre as sementes 134–142). Teto imóvel (D15 fração
360/360, D25 0/360, p90 14,9%/24,7% do NAV).

### Recomendação: BT9D20UT675 segue — o orçamento de TWAP pode continuar multiplicativo, s*(α, n)·(1−p)·(m/0,10)^(2−α)·(γ/0,08), porque os cantos medidos juntos seguem o produto das escalas separadas; o nível do s* varia ~7x do canto barato ao caro, então cotar a curva inteira (α, γ, m, p, s) na venue (M4), sem precisar de grade conjunta; teto D15/D20 pela promessa declarada

### O que o responsável pelo projeto precisa decidir (Tese 142)

1. A cotação da venue (M4) traz a curva de impacto
   inteira (expoente α, nível γ e casamento m,
   decomposição permanente p e custo s por ordem
   extra), sem a qual nem o n se decide — sabendo
   que o s* varia ~7x entre os cantos de m × γ?
2. Aceita fechar a ressalva da interação m × γ da
   T141 com esta grade (α de 1,5 a 1,75, cantos
   m ∈ {5%; 20%} × γ ∈ {0,04; 0,16} mais a base,
   p ∈ {0; 0,5}), ou a decisão espera a curva
   cotada?

Decidir junto com a T26, T36, T90, T91, T92, T93,
T94, T95, T96, T97, T98, T99, T100, T101, T102,
T103, T104, T105, T106, T107, T108, T109, T110,
T111, T112, T113, T114, T115, T116, T117, T118,
T119, T120, T121, T122, T123, T124, T125, T126,
T127, T128, T129, T130, T131, T132, T133, T134,
T135, T136, T137, T138, T139, T140, T141 e o
pacote §10.

## Tese 143 — p fino sob γ ≠ 0,08, interação p × γ (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T143_p-fino-gamma.md`;
números de `simulation/sim_t143_p_fino_gamma.py`
(self-checks OK, semente fixa 143), cenário 156
cruza os mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T142 (p fino sob γ ≠ 0,08 fora
da grade): pares BT9D15, BT9D20 (âncora) e BT9D25 em
UT675, UT45 nos pares BT9D20/BT9D25 e A75 no
BT9D20, sob gas LIN/QUAD a F̄ ∈ {10; 50}
US$/chamada, c = 10 bps linear mais impacto
γ·m^(2−α)·NAV·x^α·(p + (1−p)/n^(α−1)) com
α ∈ {1,5; 1,75} (A150/A175), γ-eq ∈ {0,04; 0,08;
0,16} (G04/G08/G16), m = 10% do NAV, p ∈ {0; 0,25;
0,5; 0,75} (P00/P25/P50/P75), n ∈ {1; 4} fatias
(células redundantes não simuladas), GEOM, MIN25 e
FIXO (média 30), em 2.000 caminhos AR(1) de 90 dias
por forma. O desconto (1−p) não depende de γ:
razão s*(p)/s*(0) da âncora a n = 4 com mediana das
razões por célula de 0,74–0,76 / 0,48–0,52 /
0,24–0,28 para p = 0,25/0,5/0,75 contra
0,75/0,50/0,25 previstos, nos três γ e nos dois α,
sem gradiente em γ; γ só escala o nível (s* da
âncora a p = 0 de US$ 9,11 a G04 até US$ 39,32 a
G16 no A150, US$ 12,91 a 55,50 no A175). Vantagem
da âncora sobre o L1 acima de ~US$ 3,5 mil em toda
combinação. UT45 negativo nesta semente (diferença
mediana −US$ 167 a −8 nas 30 combinações, 72/360
células — sinal oscilando entre as sementes
134–143). Teto imóvel (desvio máximo mediano do
D15 abaixo do da âncora em 360/360 células, D25 em
0/360, p90 14,9%/24,7% do NAV).

### Recomendação: BT9D20UT675 segue — o orçamento de TWAP continua multiplicativo, s*(α, n)·(1−p)·(m/0,10)^(2−α)·(γ/0,08), porque o desconto (1−p) medido nos quartos de p não muda de forma quando γ dobra ou cai pela metade; γ escala o nível do s* (~4x de G04 a G16 a p = 0) e p escala a fração que sobra, sem interação detectável; cotar a curva inteira (α, γ, m, p, s) na venue (M4) cotando os parâmetros separadamente, sem grade conjunta p × γ; teto D15/D20 pela promessa declarada

### O que o responsável pelo projeto precisa decidir (Tese 143)

1. A cotação da venue (M4) traz a curva de impacto
   inteira (expoente α, nível γ e casamento m,
   decomposição permanente p e custo s por ordem
   extra), sem a qual nem o n se decide — sabendo
   que o s* escala ~4x entre γ = 0,04 e 0,16 e cai
   para ~1/4 a p = 0,75?
2. Aceita fechar a ressalva do p fino sob γ ≠ 0,08
   da T142 com esta grade (α de 1,5 a 1,75,
   γ ∈ {0,04; 0,08; 0,16}, p nos quartos), ou a
   decisão espera a curva cotada?

Decidir junto com a T26, T36, T90, T91, T92, T93,
T94, T95, T96, T97, T98, T99, T100, T101, T102,
T103, T104, T105, T106, T107, T108, T109, T110,
T111, T112, T113, T114, T115, T116, T117, T118,
T119, T120, T121, T122, T123, T124, T125, T126,
T127, T128, T129, T130, T131, T132, T133, T134,
T135, T136, T137, T138, T139, T140, T141, T142 e o
pacote §10.

## Tese 144 — n = 64 fatias sob expoente α < 2 (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T144_n64-alfa.md`;
números de `simulation/sim_t144_n64_alfa.py`
(self-checks OK, semente fixa 144), cenário 157
cruza os mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T143 (n = 64 fora da grade sob
α < 2): pares BT9D15, BT9D20 (âncora) e BT9D25 em
UT675, UT45 nos pares BT9D20/BT9D25 e A75 no
BT9D20, sob gas LIN/QUAD a F̄ ∈ {10; 50}
US$/chamada, c = 10 bps linear mais impacto
γ·m^(2−α)·NAV·x^α·(p + (1−p)/n^(α−1)) com
α ∈ {1,5; 1,75} (A150/A175), γ-eq = 0,08 (G08),
m = 10% do NAV, p ∈ {0; 0,5} (P00/P50),
n ∈ {1; 4; 8; 16; 32; 64} fatias (células
redundantes não simuladas), GEOM, MIN25 e FIXO
(média 30), em 2.000 caminhos AR(1) de 90 dias por
forma. A quinta dobra vale ~1/3 da quarta por ordem
extra — e em dólares, troco: s* marginal de 32→64
com mediana de US$ 0,17/0,14 a p = 0 (A150/A175,
razão por célula 0,35/0,30 contra o marginal de
16→32) e US$ 0,11/0,06 a p = 0,5; s* médio a
n = 64 de só US$ 1,55/1,95 a p = 0, economia
mediana total de US$ 1.398/1.780 contra n = 1.
Vantagem da âncora sobre o L1 acima de ~US$ 3,0 mil
em todo n. UT45 sem separação nesta semente
(diferença mediana −US$ 57 a +35 nas 22
combinações, 123/264 células — sinal oscilando
entre as sementes 134–144). Teto imóvel (D15
264/264, D25 0/264, p90 14,9%/24,7% do NAV).

### Recomendação: BT9D20UT675 segue — a escada de marginais fecha até a quinta dobra (cada dobra ~1/5 a 1/3 da anterior por ordem extra; 32→64 já em ~US$ 0,14–0,17 a p = 0, abaixo do custo não modelado da janela longa), então n ∈ {4; 8; 16} se decide pelo s cotado contra o marginal de cada dobra, n = 32 só se a ordem extra for praticamente grátis e n = 64 nem isso; cotar a curva inteira e o custo s por ordem extra na venue (M4); teto D15/D20 pela promessa declarada

### O que o responsável pelo projeto precisa decidir (Tese 144)

1. A cotação da venue (M4) traz a curva de impacto
   inteira (expoente α, nível γ e casamento m,
   decomposição permanente p e custo s por ordem
   extra), sem a qual nem o n se decide — e o s
   cotado fica abaixo de qual marginal da escada
   (4→8 ~US$ 4,1–4,8, 8→16 ~US$ 1,3–1,4,
   16→32 ~US$ 0,4–0,5, 32→64 ~US$ 0,14–0,17,
   a p = 0)?
2. Aceita fechar a ressalva do n = 64 da T143 com
   esta grade (α de 1,5 a 1,75, γ-eq = 0,08,
   p ∈ {0; 0,5}), ou a decisão espera a curva
   cotada?

Decidir junto com a T26, T36, T90, T91, T92, T93,
T94, T95, T96, T97, T98, T99, T100, T101, T102,
T103, T104, T105, T106, T107, T108, T109, T110,
T111, T112, T113, T114, T115, T116, T117, T118,
T119, T120, T121, T122, T123, T124, T125, T126,
T127, T128, T129, T130, T131, T132, T133, T134,
T135, T136, T137, T138, T139, T140, T141, T142,
T143 e o pacote §10.

## Tese 145 — γ abaixo de 0,02 sob expoente α < 2 (tese radical, 2026-12-14)

Arquivo: `teses-radicais/T145_gamma-baixo.md`;
números de `simulation/sim_t145_gamma_baixo.py`
(self-checks OK, semente fixa 145), cenário 158
cruza os mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T144 (γ abaixo de 0,02 fora da
grade sob α < 2): pares BT9D15, BT9D20 (âncora) e
BT9D25 em UT675, UT45 nos pares BT9D20/BT9D25 e A75
no BT9D20, sob gas LIN/QUAD a F̄ ∈ {10; 50}
US$/chamada, c = 10 bps linear mais impacto
γ·m^(2−α)·NAV·x^α·(p + (1−p)/n^(α−1)) com
α ∈ {1,5; 1,75} (A150/A175), γ-eq ∈ {0,005; 0,01;
0,02; 0,08} (G005/G010/G020/G080), m = 10% do NAV,
p ∈ {0; 0,5} (P00/P50), n ∈ {1; 4} fatias (células
redundantes não simuladas), GEOM, MIN25 e FIXO
(média 30), em 2.000 caminhos AR(1) de 90 dias por
forma. A escala em γ extrapola abaixo de 0,02:
razão s*(γ)/s*(0,08) da âncora a n = 4, p = 0 com
mediana das razões 0,071/0,065 (A150/A175) a
γ = 0,005 contra 0,0625 previstos e 0,132/0,128 a
γ = 0,01 contra 0,125; s* da âncora a p = 0 de
US$ 1,22/1,75 (γ = 0,005) a US$ 18,26/27,57
(γ = 0,08). Vantagem da âncora sobre o L1 acima de
~US$ 2,7 mil em toda combinação (mínimo US$ 2.785),
encolhendo com γ sem inverter. UT45 sem separação
nesta semente (diferença mediana −US$ 147 a +51 nas
48 combinações, 240/576 células — sinal oscilando
entre as sementes 134–145). Teto imóvel (D15
288/288, D25 0/288, p90 14,9%/24,7% do NAV).

### Recomendação: BT9D20UT675 segue — o orçamento s*(α,n)·(1−p)·(m/0,10)^(2−α)·(γ/0,08) extrapola para baixo até γ = 0,005 sem grade nova; se o γ cotado vier na casa de 0,005–0,01, fatiar vale ~US$ 1–2 por ordem extra e deixa de ser decisão (n = 1 ou 4 pelo s cotado); cotar a curva inteira e o custo s por ordem extra na venue (M4); teto D15/D20 pela promessa declarada

### O que o responsável pelo projeto precisa decidir (Tese 145)

1. A cotação da venue (M4) traz a curva de impacto
   inteira (expoente α, nível γ e casamento m,
   decomposição permanente p e custo s por ordem
   extra) — e o γ cotado fica acima ou abaixo de
   0,02, onde fatiar passa a valer só ~US$ 1–4 por
   ordem extra?
2. Aceita fechar a ressalva do γ abaixo de 0,02 da
   T144 com esta grade (α de 1,5 a 1,75, γ-eq de
   0,005 a 0,08, p ∈ {0; 0,5}), ou a decisão espera
   a curva cotada?

Decidir junto com a T26, T36, T90, T91, T92, T93,
T94, T95, T96, T97, T98, T99, T100, T101, T102,
T103, T104, T105, T106, T107, T108, T109, T110,
T111, T112, T113, T114, T115, T116, T117, T118,
T119, T120, T121, T122, T123, T124, T125, T126,
T127, T128, T129, T130, T131, T132, T133, T134,
T135, T136, T137, T138, T139, T140, T141, T142,
T143, T144 e o pacote §10.

## Tese 146 — p fino sob m ≠ 10% (interação p × m) sob expoente α < 2 (tese radical, 2026-12-15)

Arquivo: `teses-radicais/T146_p-fino-m.md`;
números de `simulation/sim_t146_p_fino_m.py`
(self-checks OK, semente fixa 146), cenário 159
cruza os mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T145 (p fino sob m ≠ 10% fora da
grade sob α < 2): pares BT9D15, BT9D20 (âncora) e
BT9D25 em UT675, UT45 nos pares BT9D20/BT9D25 e A75
no BT9D20, sob gas LIN/QUAD a F̄ ∈ {10; 50}
US$/chamada, c = 10 bps linear mais impacto
γ·m^(2−α)·NAV·x^α·(p + (1−p)/n^(α−1)) com
α ∈ {1,5; 1,75} (A150/A175), γ-eq = 0,08 (G080),
m ∈ {5%; 10%; 20%} (M05/M10/M20), p ∈ {0; 0,25;
0,5; 0,75} (P00/P25/P50/P75), n ∈ {1; 4} fatias
(células redundantes não simuladas), GEOM, MIN25 e
FIXO (média 30), em 2.000 caminhos AR(1) de 90 dias
por forma. O desconto (1−p) não depende de m: razão
s*(p)/s*(0) da âncora a n = 4 com mediana das razões
0,742–0,771 / 0,489–0,514 / 0,229–0,270 para
p = 0,25/0,5/0,75 contra 0,75/0,50/0,25 previstos
nos três m e nos dois α, sem gradiente em m; m só
escala o nível (s* mediano da âncora a p = 0 de
US$ 13,29/17,64/27,04 no A150 e US$ 23,13/27,52/
31,11 no A175 a m = 5%/10%/20%). Vantagem da âncora
sobre o L1 acima de ~US$ 3,6 mil em toda combinação
(mínimo US$ 3.613). UT45 negativo nesta semente
(diferença mediana −US$ 176 a −39 nas 60
combinações, 159/720 células — sinal oscilando
entre as sementes 134–146). Teto imóvel (D15
360/360, D25 0/360, p90 14,9%/24,7% do NAV).

### Recomendação: BT9D20UT675 segue — o orçamento s*(α,n)·(1−p)·(m/0,10)^(2−α)·(γ/0,08) continua multiplicativo, p, m e γ escalam o s* de forma separável sem grade conjunta; cotar a curva inteira e o custo s por ordem extra na venue (M4), cada parâmetro separadamente; teto D15/D20 pela promessa declarada

### O que o responsável pelo projeto precisa decidir (Tese 146)

1. A cotação da venue (M4) traz a curva de impacto
   inteira (expoente α, nível γ e casamento m,
   decomposição permanente p e custo s por ordem
   extra), cada parâmetro cotável separadamente?
2. Aceita fechar a ressalva do p fino sob m ≠ 10% da
   T145 com esta grade (α de 1,5 a 1,75, m de 5% a
   20%, p nos quartos), ou a decisão espera a curva
   cotada?

Decidir junto com a T26, T36, T90–T145 e o
pacote §10.

## Tese 147 — γ muito baixo (abaixo de 0,005) sob expoente α < 2 (tese radical, 2026-12-15)

Arquivo: `teses-radicais/T147_gamma-muito-baixo.md`;
números de `simulation/sim_t147_gamma_muito_baixo.py`
(self-checks OK, semente fixa 147), cenário 160
cruza os mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T146 (γ abaixo de 0,005 fora da
grade sob α < 2): pares BT9D15, BT9D20 (âncora) e
BT9D25 em UT675, UT45 nos pares BT9D20/BT9D25 e A75
no BT9D20, sob gas LIN/QUAD a F̄ ∈ {10; 50}
US$/chamada, c = 10 bps linear mais impacto
γ·m^(2−α)·NAV·x^α·(p + (1−p)/n^(α−1)) com
α ∈ {1,5; 1,75} (A150/A175), γ-eq ∈ {0,001; 0,002;
0,005; 0,08} (G001/G002/G005/G080), m = 10% (M10),
p ∈ {0; 0,5} (P00/P50), n ∈ {1; 4} fatias (células
redundantes não simuladas), GEOM, MIN25 e FIXO
(média 30), em 2.000 caminhos AR(1) de 90 dias por
forma. A escala em γ extrapola duas ordens abaixo
da base e o s* vira centavos: s* mediano da âncora
a p = 0 de US$ 0,20/0,38/1,08/20,70 (A150) e
US$ 0,29/0,56/1,53/29,40 (A175) a γ = 0,001/0,002/
0,005/0,08, economia total de fatiar a γ = 0,001 de
só US$ 8,80/12,86 em 90 dias; razão s*(γ)/s*(0,08)
com mediana das razões 0,009–0,010 / 0,018–0,020 /
0,053–0,058 contra 0,0125/0,025/0,0625 previstos
(ruído de razão de medianas com economia de dezenas
de dólares). Vantagem da âncora sobre o L1 acima de
~US$ 3,0 mil em toda combinação (mínimo US$ 3.021).
UT45 negativo nesta semente (diferença mediana
−US$ 329 a −20 nas 48 combinações, 96/576 células —
sinal oscilando entre as sementes 134–147). Teto
imóvel (D15 288/288, D25 0/288, p90 14,9%/24,7% do
NAV).

### Recomendação: BT9D20UT675 segue — o orçamento s*(α,n)·(1−p)·(m/0,10)^(2−α)·(γ/0,08) continua multiplicativo até γ = 0,001, e numa venue com γ dessa ordem fatiar não paga custo de ordem extra (s* em centavos), enquanto a banda contra o L1 diário segue valendo milhares; cotar a curva inteira e o custo s por ordem extra na venue (M4), cada parâmetro separadamente; teto D15/D20 pela promessa declarada

### O que o responsável pelo projeto precisa decidir (Tese 147)

1. A cotação da venue (M4) traz a curva de impacto
   inteira (expoente α, nível γ e casamento m,
   decomposição permanente p e custo s por ordem
   extra), cada parâmetro cotável separadamente?
2. Aceita fechar a ressalva do γ abaixo de 0,005 da
   T146 com esta grade (α de 1,5 a 1,75, γ de 0,001
   a 0,08), ou a decisão espera a curva cotada?

Decidir junto com a T26, T36, T90–T146 e o
pacote §10.

## Tese 148 — m fino (7,5%/15%) sob γ ≠ 0,08, expoente α < 2 (tese radical, 2026-12-15)

Arquivo: `teses-radicais/T148_m-fino-gamma.md`;
números de `simulation/sim_t148_m_fino_gamma.py`
(self-checks OK, semente fixa 148), cenário 161
cruza os mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T147 (m fino sob γ ≠ 0,08 fora
da grade sob α < 2): pares BT9D15, BT9D20 (âncora)
e BT9D25 em UT675, UT45 nos pares BT9D20/BT9D25 e
A75 no BT9D20, sob gas LIN/QUAD a F̄ ∈ {10; 50}
US$/chamada, c = 10 bps linear mais impacto
γ·m^(2−α)·NAV·x^α·(p + (1−p)/n^(α−1)) com
α ∈ {1,5; 1,75} (A150/A175), γ-eq ∈ {0,01; 0,08}
(G010/G080), m ∈ {7,5%; 10%; 15%} (M075/M100/M150),
p ∈ {0; 0,5} (P00/P50), n ∈ {1; 4} fatias (células
redundantes não simuladas), GEOM, MIN25 e FIXO
(média 30), em 2.000 caminhos AR(1) de 90 dias por
forma. A escala interior se confirma nos dois γ:
mediana das razões s*(m)/s*(10%) da âncora de
0,853/0,828 a m = 7,5% e 1,237/1,246 a m = 15%
(A150, γ = 0,01/0,08) contra 0,866/1,225 previstos,
e 0,931/0,921 e 1,104/1,145 (A175) contra
0,931/1,107, sem gradiente sistemático em γ.
Vantagem da âncora sobre o L1 acima de ~US$ 3,2 mil
em toda combinação (mínimo US$ 3.230). UT45 sem
separação (diferença mediana −US$ 179 a +US$ 69 nas
72 combinações, 332/864 células — sinal oscilando
entre as sementes 134–148). Teto imóvel (D15
432/432, D25 0/432, p90 14,9%/24,7% do NAV).

### Recomendação: BT9D20UT675 segue — o orçamento s*(α,n)·(1−p)·(m/0,10)^(2−α)·(γ/0,08) continua multiplicativo também nos pontos interiores de m e sob γ baixo, e errar m entre 7,5% e 15% erra o s* por no máximo ~±25% (A150) ou ~±10% (A175); cotar a curva inteira e o custo s por ordem extra na venue (M4), cada parâmetro separadamente; teto D15/D20 pela promessa declarada

### O que o responsável pelo projeto precisa decidir (Tese 148)

1. A cotação da venue (M4) traz a curva de impacto
   inteira (expoente α, nível γ e casamento m,
   decomposição permanente p e custo s por ordem
   extra), cada parâmetro cotável separadamente?
2. Aceita fechar a ressalva do m fino sob γ ≠ 0,08
   da T147 com esta grade (α de 1,5 a 1,75, γ de
   0,01 a 0,08, m de 7,5% a 15%), ou a decisão
   espera a curva cotada?

Decidir junto com a T26, T36, T90–T147 e o
pacote §10.

## Tese 149 — γ = 0 exato (venue sem impacto), expoente α < 2 (tese radical, 2026-12-15)

Arquivo: `teses-radicais/T149_gamma-zero.md`;
números de `simulation/sim_t149_gamma_zero.py`
(self-checks OK, semente fixa 149), cenário 162
cruza os mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T148 (γ = 0 exato fora da grade
sob α < 2): pares BT9D15, BT9D20 (âncora) e BT9D25
em UT675, UT45 nos pares BT9D20/BT9D25 e A75 no
BT9D20, sob gas LIN/QUAD a F̄ ∈ {10; 50}
US$/chamada, c = 10 bps linear mais impacto
γ·m^(2−α)·NAV·x^α·(p + (1−p)/n^(α−1)) com
α ∈ {1,5; 1,75} (A150/A175), γ-eq ∈ {0; 0,08}
(G000/G080), m = 10% (M100), p ∈ {0; 0,5}
(P00/P50), n ∈ {1; 4} fatias (células redundantes
não simuladas), GEOM, MIN25 e FIXO (média 30), em
2.000 caminhos AR(1) de 90 dias por forma. A
γ = 0 o NAV de todas as regras é exatamente
invariante a α/p/n (spread US$ 0,00), a economia
de fatiar e o s* são exatamente zero nas 336
células BE — qualquer s > 0 por ordem extra torna
fatiar estritamente perdedor; a γ = 0,08 o s*
mediano da âncora é US$ 16,81. A banda vence o L1
mesmo sem impacto (vantagem da âncora de
US$ 1.283–4.956 nas 12 combinações únicas, mediana
US$ 2.875). UT45 sem separação (diferença mediana
−US$ 318 a +US$ 235 nas 24 combinações únicas —
sinal oscilando entre as sementes 134–149). Teto
imóvel (D15 72/72, D25 0/72, p90 14,9%/24,7% do
NAV).

### Recomendação: BT9D20UT675 segue — fatiar tem interruptor limpo: impacto ≈ 0 na cotação (M4) ⇒ n = 1 sem perda e s nem precisa ser cotado; impacto > 0 ⇒ vale o orçamento multiplicativo das T136–T148; banda/teto se justificam pelo gas/chamadas mesmo sem impacto; teto D15/D20 pela promessa declarada

### O que o responsável pelo projeto precisa decidir (Tese 149)

1. A cotação da venue (M4) mede primeiro se há
   impacto além do c linear — e só cota o custo s
   por ordem extra se o impacto for > 0?
2. Aceita fechar a ressalva do γ = 0 exato da T148
   com esta grade (α de 1,5 a 1,75, γ ∈ {0; 0,08}),
   ou a decisão espera a curva cotada?

Decidir junto com a T26, T36, T90–T148 e o
pacote §10.

## Tese 150 — n = 128 fatias, expoente α < 2 (tese radical, 2026-12-15)

Arquivo: `teses-radicais/T150_n128-alfa.md`;
números de `simulation/sim_t150_n128_alfa.py`
(self-checks OK, semente fixa 150), cenário 163
cruza os mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T149 (n = 128 fora da grade
sob α < 2): pares BT9D15, BT9D20 (âncora) e BT9D25
em UT675, UT45 nos pares BT9D20/BT9D25 e A75 no
BT9D20, sob gas LIN/QUAD a F̄ ∈ {10; 50}
US$/chamada, c = 10 bps linear mais impacto
γ·m^(2−α)·NAV·x^α·(p + (1−p)/n^(α−1)) com
α ∈ {1,5; 1,75} (A150/A175), γ-eq = 0,08 (G08),
m = 10%, p ∈ {0; 0,5} (P00/P50),
n ∈ {1; 4; 8; 16; 32; 64; 128} fatias (células
redundantes não simuladas), GEOM, MIN25 e FIXO
(média 30), em 2.000 caminhos AR(1) de 90 dias por
forma. A sexta dobra vale ~1/3 da quinta por ordem
extra e só centavos: s* marginal 64→128 mediano
US$ 0,06 (A150) / US$ 0,04 (A175) a p = 0,
US$ 0,04/0,02 a p = 0,5, acrescentando só
~US$ 35–59 à economia de 90 dias; s* médio a
n = 128 de US$ 0,81/0,98. Vantagem da âncora sobre
o L1 acima de ~US$ 3,2 mil nas 26 combinações
α × p/n. UT45 sem separação na âncora (diferença
mediana −US$ 152 a −US$ 12, 0/26 positivas —
sinal oscilando entre as sementes 134–150). Teto
imóvel (D15 312/312, D25 0/312, p90 14,9%/24,7%
do NAV).

### Recomendação: BT9D20UT675 segue — decidir n ∈ {4; 8; 16} pelo s cotado contra o marginal de cada dobra; n = 32 só se a ordem extra for praticamente grátis e n ≥ 64 nem isso (janela longa não modelada domina); banda/teto se justificam pelo gas/chamadas; teto D15/D20 pela promessa declarada

### O que o responsável pelo projeto precisa decidir (Tese 150)

1. Aceita fechar a pergunta do n em toda a grade
   (além de 16 fatias o retorno é centavos) e
   decidir n ∈ {4; 8; 16} pelo custo s cotado na
   venue (M4)?
2. Aceita esta grade (α de 1,5 a 1,75, γ-eq =
   0,08, n até 128) como fecho da ressalva da
   T149, ou a decisão espera a curva cotada?

Decidir junto com a T26, T36, T90–T149 e o
pacote §10.

## Tese 151 — rebate maker (c < 0), expoente α < 2 (tese radical, 2026-12-15)

Arquivo: `teses-radicais/T151_rebate-maker.md`;
números de `simulation/sim_t151_rebate_maker.py`
(self-checks OK, semente fixa 151), cenário 164
cruza os mesmos números. Nada aplicado ao contrato.

Fecha a ressalva do rebate maker aberta desde a
T127 (c fixo em 10 bps taker em T127–T150): pares
BT9D15, BT9D20 (âncora) e BT9D25 em UT675, UT45
nos pares BT9D20/BT9D25 e A75 no BT9D20, sob gas
LIN/QUAD a F̄ ∈ {10; 50} US$/chamada, c ∈
{−5; 0; 10} bps linear sobre o giro mais impacto
γ·m^(2−α)·NAV·x^α·(p + (1−p)/n^(α−1)) com
α ∈ {1,5; 1,75} (A150/A175), γ-eq = 0,08 (G08),
m = 10%, p ∈ {0; 0,5} (P00/P50), n ∈ {1; 4} fatias
(células redundantes não simuladas), GEOM, MIN25 e
FIXO (média 30), em 2.000 caminhos AR(1) de 90 dias
por forma. O rebate paga quem gira mais (giro
mediano do L1 ~US$ 430 mil contra ~US$ 182 mil da
âncora; ganho de NAV de c = +10 para −5 bps de
US$ 611 mediano no L1 contra US$ 247 na âncora),
mas a vantagem mediana da âncora sobre o L1 cai só
de US$ 3.918 para US$ 3.526 (mínimo US$ 1.664 nas
72 células a c = −5); inclinação de ~US$ 19–28/bp
e rebate de equilíbrio implícito de −115 a
−224 bps. UT45 sem separação em nenhum c (mediana
−US$ 40 a −US$ 26 — sinal oscilando entre as
sementes 134–151). s* invariante a c (âncora n = 4,
p = 0: US$ 19,04/18,80/18,73 A150 a c = −5/0/+10).
Teto imóvel (D15 216/216, D25 0/216, p90
14,9%/24,7% do NAV).

### Recomendação: BT9D20UT675 segue — rebate maker é orçamento, não desenho (nenhum rebate plausível inverte a banda; seria preciso −115 bps ou mais); se a venue pagar rebate, o ganho mediano é ~US$ 247/90 dias contra o risco não modelado de não-preenchimento/seleção adversa; banda/teto se justificam pelo gas/chamadas; teto D15/D20 pela promessa declarada

### O que o responsável pelo projeto precisa decidir (Tese 151)

1. Aceita fechar a ressalva do rebate maker e
   tratar c como item de orçamento da cotação da
   venue (M4), não como variável de desenho?
2. Aceita esta grade (c de −5 a +10 bps, α de 1,5
   a 1,75, γ-eq = 0,08) como fecho, ou a decisão
   espera a curva cotada com preenchimento maker
   medido?

Decidir junto com a T26, T36, T90–T150 e o
pacote §10.

## Tese 152 — c taker alto (25/50 bps), expoente α < 2 (tese radical, 2026-12-15)

Arquivo: `teses-radicais/T152_c-taker-alto.md`;
números de `simulation/sim_t152_c_taker_alto.py`
(self-checks OK, semente fixa 152), cenário 165
cruza os mesmos números. Nada aplicado ao contrato.

Fecha o lado oposto da T151 (venue cara, taker sem
desconto): pares BT9D15, BT9D20 (âncora) e BT9D25
em UT675, UT45 nos pares BT9D20/BT9D25 e A75 no
BT9D20, sob gas LIN/QUAD a F̄ ∈ {10; 50}
US$/chamada, c ∈ {10; 25; 50} bps linear sobre o
giro mais impacto
γ·m^(2−α)·NAV·x^α·(p + (1−p)/n^(α−1)) com
α ∈ {1,5; 1,75} (A150/A175), γ-eq = 0,08 (G08),
m = 10%, p ∈ {0; 0,5} (P00/P50), n ∈ {1; 4} fatias
(células redundantes não simuladas), GEOM, MIN25 e
FIXO (média 30), em 2.000 caminhos AR(1) de 90 dias
por forma. c alto pune quem gira mais (giro mediano
do L1 ~US$ 426 mil contra ~US$ 181 mil da âncora):
a vantagem mediana da âncora sobre o L1 sobe de
US$ 3.830 (c = 10) para US$ 4.221 (c = 25) e
US$ 4.907 (c = 50), mínimo US$ 3.118 nas 72 células
a c = 50; inclinação de ~US$ 25/bp nos seis grupos
α/p/n, igual nos trechos 10→25 e 25→50 — a reta da
T151 extrapola sem curvatura. Perda de NAV de
c = 10 a 50 de US$ 639 mediana na âncora
(~US$ 16/bp) contra US$ 1.601 no L1 (~US$ 40/bp).
UT45 sem separação em nenhum c (mediana
−US$ 106/−93/−104 a c = 10/25/50 — sinal oscilando
entre as sementes 134–152). s* invariante a c
também no lado alto (âncora n = 4, p = 0:
US$ 18,36/18,12/18,33 A150 a c = 10/25/50). Teto
imóvel (D15 216/216, D25 0/216, p90 14,9%/24,7% do
NAV).

### Recomendação: BT9D20UT675 segue — venue cara pede negociação de c, não banda mais larga (a banda já gira 2,4x menos que o diário; cada bp de c vale ~US$ 16/bp de NAV da âncora e ~US$ 25/bp de vantagem, linear de −5 a 50 bps com a T151); teto D15/D20 pela promessa declarada

### O que o responsável pelo projeto precisa decidir (Tese 152)

1. Aceita fechar os dois lados de c (rebate maker
   T151 e taker alto T152) e tratar c só como item
   de orçamento da cotação da venue (M4)?
2. Aceita esta grade (c de −5 a 50 bps nas duas
   teses, α de 1,5 a 1,75, γ-eq = 0,08) como fecho,
   ou a decisão espera c correlacionado com |r|
   medido (spread em estresse)?

Decidir junto com a T26, T36, T90–T151 e o
pacote §10.

## Tese 153 — c correlacionado com |r| (spread abre em estresse), expoente α < 2 (tese radical, 2026-12-15)

Arquivo: `teses-radicais/T153_c-estresse.md`;
números de `simulation/sim_t153_c_estresse.py`
(self-checks OK, semente fixa 153), cenário 166
cruza os mesmos números. Nada aplicado ao contrato.

Fecha a ressalva da T152 à mesma média
incondicional: c̄ = 10 bps com
c_t = c̄·((1−w) + w·|r_t|/E|r|) (LIN) ou
c̄·((1−w) + w·r_t²/E[r²]) (QUAD), w ∈ {0; 1 LIN;
1 QUAD}; pares BT9D15, BT9D20 (âncora) e BT9D25
em UT675, UT45 nos pares BT9D20/BT9D25 e A75 no
BT9D20, sob gas LIN/QUAD a F̄ ∈ {10; 50}
US$/chamada, mais impacto
γ·m^(2−α)·NAV·x^α·(p + (1−p)/n^(α−1)) com
α ∈ {1,5; 1,75} (A150/A175), γ-eq = 0,08 (G08),
m = 10%, p ∈ {0; 0,5} (P00/P50), n ∈ {1; 4} fatias
(células redundantes não simuladas), GEOM, MIN25 e
FIXO (média 30), em 2.000 caminhos AR(1) de 90 dias
por forma. A previsão inverte: à mesma média, a
correlação com estresse alarga a vantagem mediana
da âncora sobre o L1 de US$ 3.957 (fixo) para
US$ 4.113 (LIN) e US$ 4.239 (QUAD), ganho pareado
QUAD de +US$ 197 mediano e positivo nas 72 células
— o giro do L1 também é proporcional a |r|, então
o spread em estresse pune quem gira sempre, não
quem gira no teto. Perda de NAV contra o fixo de
US$ 128/235 mediana na âncora (LIN/QUAD) contra
US$ 247/445 no L1: c efetivo de ~17/23 bps na
âncora a média de 10 bps — cotar c efetivo, não a
média (M4). UT45 sem separação nas três formas
(mediana −US$ 88/−95/−119 — sinal oscilando entre
as sementes 134–153). s* quase invariante à forma
de c (âncora n = 4, p = 0: US$ 19,21/18,42/18,22
A150 a fixo/LIN/QUAD). Teto imóvel (D15 72/72,
D25 0/72, p90 14,9%/24,7% do NAV).

### Recomendação: BT9D20UT675 segue — nem spread em estresse encolhe a vantagem da banda (alarga); com T151+T152, c está fechado em nível, inclinação e forma, restando cotar c efetivo na venue (M4); teto D15/D20 pela promessa declarada

### O que o responsável pelo projeto precisa decidir (Tese 153)

1. Aceita fechar c também em forma (fixo/LIN/QUAD à
   mesma média) e tratar spread em estresse só como
   item de cotação — pedir c efetivo ponderado por
   |r|/r², não c médio (M4)?
2. Aceita esta grade (c̄ = 10 bps, w = 1 LIN/QUAD,
   α de 1,5 a 1,75, γ-eq = 0,08) como fecho, ou a
   decisão espera c correlacionado com o desvio
   acumulado/regime medido?

Decidir junto com a T26, T36, T90–T152 e o
pacote §10.

## Tese 154 — peso intermediário w = 0,5 do c correlacionado com |r|, expoente α < 2 (tese radical, 2026-12-15)

Arquivo: `teses-radicais/T154_c-estresse-w50.md`;
números de `simulation/sim_t154_c_estresse_w50.py`
(self-checks OK, semente fixa 154), cenário 167
cruza os mesmos números. Nada aplicado ao contrato.

A T153 mediu só os extremos w ∈ {0; 1 LIN; 1 QUAD}
(c̄ = 10 bps); esta mede o meio, w = 0,5 LIN/QUAD,
na mesma grade (α ∈ {1,5; 1,75}, γ-eq = 0,08,
m = 10%, p ∈ {0; 0,5}, n ∈ {1; 4}, pares
BT9D15/BT9D20 (âncora)/BT9D25 UT675, UT45
BT9D20/BT9D25, A75 BT9D20, gas LIN/QUAD a
F̄ ∈ {10; 50}, GEOM/MIN25/FIXO, 2.000 caminhos
AR(1) de 90 dias por forma). A vantagem já alarga
no meio: US$ 3.864 (fixo) → US$ 3.936 (LIN w = 0,5)
e US$ 3.904 (QUAD w = 0,5) mediana, ganho pareado
+US$ 44 (64/72 células) e +US$ 64 (55/72) — ~1/3 do
ganho de w = 1 da T153, mas cruzando sementes.
Perda de NAV contra o fixo de US$ 64/123 mediana na
âncora (metade dos US$ 128/235 de w = 1) contra
US$ 107/177 no L1: c efetivo ~14/17 bps na âncora,
interpolação ~linear do custo absoluto em w. UT45
sem separação (−US$ 35/−35/−25 — sinal oscilando
entre as sementes 134–154). s* quase invariante a w.
Teto imóvel (D15 72/72, D25 0/72, p90 14,9%/24,7%
do NAV).

### Recomendação: BT9D20UT675 segue — nem a mistura plausível w = 0,5 encolhe a vantagem; com T151+T152+T153, c está fechado em nível, inclinação, forma e peso, restando cotar c efetivo com w estimado (M4); teto D15/D20 pela promessa declarada

### O que o responsável pelo projeto precisa decidir (Tese 154)

1. Aceita fechar c também em peso (w = 0,5 medido,
   custo absoluto interpolando ~linear em w) e
   tratar w só como parâmetro da cotação de c
   efetivo (M4)?
2. Aceita esta grade (c̄ = 10 bps, w = 0,5 LIN/QUAD,
   α de 1,5 a 1,75, γ-eq = 0,08) como fecho, ou a
   decisão espera w entre 0,5 e 1 na mesma semente /
   c correlacionado com desvio acumulado/regime?

Decidir junto com a T26, T36, T90–T153 e o
pacote §10.

## Tese 155 — curva em w do c correlacionado com |r| na mesma semente, expoente α < 2 (tese radical, 2026-12-15)

Arquivo: `teses-radicais/T155_c-estresse-curva-w.md`;
números de `simulation/sim_t155_c_estresse_curva_w.py`
(self-checks OK, semente fixa 155), cenário 168
cruza os mesmos números. Nada aplicado ao contrato.

A T153 mediu w = 1 (semente 153) e a T154 w = 0,5
(semente 154), com ganho pareado a w = 0,5 de ~1/3
do de w = 1 cruzando sementes; esta mede
w ∈ {0 (fixo); 0,5 LIN; 1 LIN; 0,5 QUAD; 1 QUAD}
(c̄ = 10 bps) na mesma semente/grade (α ∈ {1,5;
1,75}, γ-eq = 0,08, m = 10%, p ∈ {0; 0,5},
n ∈ {1; 4}, pares BT9D15/BT9D20 (âncora)/BT9D25
UT675, UT45 BT9D20/BT9D25, A75 BT9D20, gas
LIN/QUAD a F̄ ∈ {10; 50}, GEOM/MIN25/FIXO, 2.000
caminhos AR(1) de 90 dias por forma). Na mesma
semente a curva é quase linear: ganho pareado
+US$ 51/+84 (LIN w = 0,5/1, positivo em 62/72 e
66/72 células) e +US$ 63/+112 (QUAD, 63/72 e
62/72), razão ganho(0,5)/ganho(1) de 0,61/0,56 —
o ~1/3 era ruído entre sementes. Vantagem mediana
da âncora US$ 4.005 (fixo) → 4.041/4.078 (LIN) e
4.071/4.047 (QUAD). Perda de NAV contra o fixo de
US$ 58/144 (LIN) e US$ 136/288 (QUAD) na âncora
contra US$ 114/224 e US$ 196/392 no L1: c efetivo
~13/18 e ~18/26 bps na âncora, interpolação
~linear em w. UT45 negativo nos cinco c
(−US$ 157 a −94 — sinal oscilando entre as
sementes 134–155). s* quase invariante a w. Teto
imóvel (D15 72/72, D25 0/72, p90 14,9%/24,7% do
NAV).

### Recomendação: BT9D20UT675 segue — a curva em w é quase linear na mesma semente, então interpolar c efetivo com w estimado é seguro; com T151+T152+T153+T154, c está fechado em nível, inclinação, forma, peso e curva, restando cotar c efetivo com w (M4); teto D15/D20 pela promessa declarada

### O que o responsável pelo projeto precisa decidir (Tese 155)

1. Aceita fechar c também em curva (w = 0,5 e 1 na
   mesma semente, ganho e perda ~lineares em w) e
   tratar w só como parâmetro da cotação de c
   efetivo (M4)?
2. Aceita esta grade (c̄ = 10 bps, w ∈ {0; 0,5; 1}
   LIN/QUAD, α de 1,5 a 1,75, γ-eq = 0,08) como
   fecho, ou a decisão espera w = 0,25/0,75 / c
   correlacionado com desvio acumulado/regime?

Decidir junto com a T26, T36, T90–T154 e o
pacote §10.

## Tese 156 — w nos quartos do c correlacionado com |r| na mesma semente, expoente α < 2 (tese radical, 2026-12-15)

Arquivo: `teses-radicais/T156_c-estresse-w-quartos.md`;
números de `simulation/sim_t156_c_estresse_w_quartos.py`
(self-checks OK, semente fixa 156), cenário 169
cruza os mesmos números. Nada aplicado ao contrato.

A T155 mediu w ∈ {0 (fixo); 0,5; 1} LIN/QUAD na
mesma semente e achou curva quase linear, mas
ressalvou w = 0,25/0,75 fora da grade; esta mede
w ∈ {0 (fixo); 0,25; 0,5; 0,75; 1} LIN/QUAD
(c̄ = 10 bps) na mesma semente/grade (α ∈ {1,5;
1,75}, γ-eq = 0,08, m = 10%, p ∈ {0; 0,5},
n ∈ {1; 4}, pares BT9D15/BT9D20 (âncora)/BT9D25
UT675, UT45 BT9D20/BT9D25, A75 BT9D20, gas
LIN/QUAD a F̄ ∈ {10; 50}, GEOM/MIN25/FIXO, 2.000
caminhos AR(1) de 90 dias por forma). Nos quartos
a reta se confirma ponto a ponto: ganho pareado
+US$ 21/+45/+66/+93 (LIN w = 0,25/0,5/0,75/1,
positivo em 61–65/72 células) e
+US$ 38/+78/+126/+158 (QUAD, 60–68/72), razões
ganho(w)/ganho(1) de 0,23/0,48/0,71 e
0,24/0,49/0,80 contra 0,25/0,50/0,75 da reta.
Vantagem mediana da âncora US$ 3.678 (fixo) →
3.771 (LIN w = 1) e 3.852 (QUAD w = 1). Perda de
NAV contra o fixo de US$ 36/73/111/138 (LIN) e
US$ 72/127/187/258 (QUAD) na âncora contra
US$ 56/114/170/227 e US$ 101/201/311/407 no L1:
c efetivo ~12/14/16/18 e ~14/17/20/24 bps na
âncora, interpolação linear em w em qualquer
quarto. UT45 negativo nos nove c (−US$ 49 a
−119 — sinal oscilando entre as sementes
134–156). s* quase invariante a w. Teto imóvel
(D15 72/72, D25 0/72, p90 14,9%/24,7% do NAV).

### Recomendação: BT9D20UT675 segue — nos quartos a curva em w segue a reta ponto a ponto, então interpolar c efetivo com w estimado é seguro em qualquer quarto; com T151–T155, c está fechado em nível, inclinação, forma, peso, curva e quartos, restando cotar c efetivo com w (M4); teto D15/D20 pela promessa declarada

### O que o responsável pelo projeto precisa decidir (Tese 156)

1. Aceita fechar c também nos quartos (w = 0,25 e
   0,75 na mesma semente, ganho e perda lineares
   em w ponto a ponto) e tratar w só como
   parâmetro da cotação de c efetivo (M4)?
2. Aceita esta grade (c̄ = 10 bps, w nos quartos
   LIN/QUAD, α de 1,5 a 1,75, γ-eq = 0,08) como
   fecho, ou a decisão espera c correlacionado
   com desvio acumulado/regime/tamanho do trade?

Decidir junto com a T26, T36, T90–T155 e o
pacote §10.

## Decisões em aberto — checklist para o responsável pelo projeto


- [ ] **Pacote §10 (colateral USDC + lote semanal + Hyperliquid maker):** aceita ou recusa? (Muda as Teses 1 e 7 — decidir primeiro.)
- [ ] **Tese 1 ou Tese 2?** (Recomendação: Tese 1, se o pacote for recusado.)
- [ ] **Tese 4:** aprova a reconciliação do nocional? Qual forma (reverter / pausar / segurar)? A trava pode bloquear resgate? Tolerância de divergência (2%?) e venue (GMX ou Hyperliquid primeiro)?
- [ ] **Tese 7:** aprova a desalavancagem parcial? Limiar (25% do NAV inicial?), alvo (1,5x?), regra de volta a 2x? Aceita a mudança na promessa do produto?
- [ ] **Tese 15 (inverso via puts):** aceita a mudança na promessa (−0,5x no dia de +50%, −0,05x no dia de +100%)? Qual venue (Deribit centralizada vs on-chain fina)? Decidir contra o pacote §10, não isolada — se o pacote for aceito, a T15 é arquivada como alternativa documentada.
- [ ] **Tese 16 (inverso via DLC P2P):** decide junto com o pacote §10, não depois dele — a identidade BTC nativo vale ~16 pontos de carry/ano? Qual o orçamento de prêmio (1–8% APY, padrão 3%)? Aceita o lote semanal de mint/resgate? Autoriza o protótipo Signet de uma perna? Oráculos e provedores compartilhados com o Satoshi Dollar?
- [ ] **Tese 17 (alvo mensal −1x):** aceita que o produto vire mensal (aposta no fim do mês, não hedge diário)? Aceita o lote mensal de mint/resgate (até T+30)? Banda de ±20% ou mensal puro? Short 2x (fronteira +50%/mês, morre num mês de +2%/dia) ou 1x USDC (fronteira +100%/mês, deriva até −9,6x)? Ordenar o backtest de história real (M9) antes de decidir? Decidir contra o pacote §10, não isolada.
- [ ] **Tese 18 (rebalanceamento por sinal):** ordenar o backtest de história real (M9) incluindo a T18 antes de adotar, ou arquivar já (5% perde do pacote em custo: −4,00% a −4,29%/ano vs −1,55%/ano; estrito 10% vence num ano toy e não no outro)? Se apoiar: limiar 10% + cooldown? Sinal substitui/combina com o desvio da Tese 3? Aceita o custo on-chain do histórico de 7 dias no keeper?
- [ ] **Tese 19 (vault pareado UP/DOWN):** o UP interessa como produto? Variante A (estável 1:1, quebra lastro em BTC) ou B (BTC 1:2, UP +2x)? Híbrido com perp no excesso ou pareado puro com fila? Prêmio de pareamento ao UP até quanto? Trilha pareada no backtest M9? Decidir junto com o pacote §10 — se ele for recusado, a T19-B é a única rota sem venue que mantém lastro/resgate em BTC.
- [ ] **Tese 20 (futuros datados):** o pacote §10 deve ajustar delta em vez de liquidar cheio toda semana (~1,47 ponto/ano no modelo — re-derivar o −1,55%/ano antes de decidir)? Carry travado trimestral vale venue centralizada com custódia? Medir base trimestral realizada junto do M9 (régua: equilíbrio +4,13%/ano)? Fut-hold trimestral como série separada ou arquivar com a T17? Decidir junto com o pacote §10 e a Tese 1.
- [ ] **Tese 21 (vol-target):** série −0,5x fixa como produto separado ou −1x ou nada? A redução simétrica de L está arquivada, restando só a assimétrica da Tese 7? Trilhas fixo-0,5/adapt no backtest M9? Decidir junto com o pacote §10 e a Tese 7.
- [ ] **Tese 22 (rendimento do colateral):** yield fora do argumento de viabilidade (equilíbrio 16,67–86,42%/ano) ou cotar rendimento/risco reais antes de arquivar? Knock-out com piso (segregação) como produto nomeado ou proteção só via Tese 7? Se segregar: teto de `f` (0,25?) e fila de resgate da fração ilíquida? Decidir junto com o pacote §10 e a Tese 7.
- [ ] **Tese 23 (tranches escalonadas):** se o pacote §10 for aceito, bloco semanal ou ESC-7 (mint diário, mesmo custo maker proporcional, +US$ 1.493,61 no crash e US$ 24.080,81 vs US$ 4.900,21 no rally rápido)? Aceita exposição média na entrada (`L_eff` ≠ 1)? Tranche morta fica morta, recapitaliza ou reabre pelo seguro? Medir custo fixo de keeper/gás por liquidação (×7/semana)? Decidir junto com o pacote §10.
- [ ] **Tese 24 (numerário):** o produto é −1x em dólar (≈−2x em BTC perto da âncora; crash devolve 14,1234 BTC vs 3,4523 da âncora em BTC) — confirma e rotula assim no whitepaper/README, ou a promessa é em BTC? Série DOWN-BTC separada ou arquivar? Se houver série, payoff côncavo via puts (T15) ou delta hedge (super-replica e morre no salto duplo)? Decidir junto com o pacote §10.
- [ ] **Tese 25 (reserva de suavização):** seguro financiado por retenção de ganhos (SUAVE: +US$ 4.172,98 no lateral volátil, −13,4% no crash, zero na emboscada da semana 1, US$ 54.971,93 de piso após crash) ou nomear o efeito como desalavancagem pós-ganho junto da Tese 7? R precificada no mint/resgate ou mutualizada entre coortes? Decidir junto com o pacote §10, a Tese 7 e a T22.
- [ ] **Tese 26 (banda de preço):** banda estreita arquivada (BANDA-5: US$ 15.996,94 vs US$ 73.799,63 na oscilação ±7%; BANDA-10: US$ 745,64 na ±12%) e banda larga como disjuntor do pacote (BANDA-25: idêntica em 11/14 caminhos, US$ 37.745,54 vs US$ 4.901,34 no rally rápido)? Largura e simetria? Fechamento diário ou keeper intradia? Frequência de disparos no M9 antes de decidir? Decidir junto com o pacote §10 e a T23.
- [ ] **Tese 27 (short multi-venue):** critério de perda esperada (venue única) ou de sobrevivência a um evento (DIV-50: falha de uma venue deixa US$ 46.854,49 no plano e US$ 161.548,81 pós-crash, mas P(alguma perda) dobra e a média piora com custo fixo)? A partir de que NAV dividir? 2 ou 4 venues com independência real? Fatia morta no resgate? Medir custo fixo por venue (M4) e diferencial de funding (M8)? Decidir junto com o pacote §10 e a Tese 4.

- [ ] **Tese 28 (empréstimo com loop):** corrigir o registro da Tese 6 (sob o pacote §10 o loop alcança −1x; arquivação vale só pré-pacote)? Cotar pool real antes de arquivar (grades ilustrativas: plano EMP-1.0 US$ 89.497,38 vs pacote US$ 93.708,98, fronteira +60% vs +100%, piso de US$ 28.800,00 na emboscada +70%)? Fatia/contingência/série knock-out? Decidir junto com o pacote §10, a Tese 4 e a T27.
- [ ] **Tese 29 (funding gate):** a promessa −1x admite desligar/reduzir por funding (plano a −20%: GATE-0 US$ 89.599,96 vs pacote US$ 72.512,68; mas crash a −20% de funding: GATE-0 US$ 101.280,89 vs US$ 304.807,91 — desliga o hedge no regime do M8), ou regime se resolve trocando de venue/mecanismo? Série nomeada ou regra principal? Limiar só após o M9? Decidir junto com o pacote §10, a Tese 5 e a T27.
- [ ] **Tese 30 (swing pricing):** netting de mint/resgate no lote semanal já no desenho (resgate 50% + mint 50% no estresse: US$ 1.965,00 brutos vs US$ 0 compensados)? Ajuste anti-diluição acima de limiar de fluxo (resgate de 90% no estresse deixa quem fica a US$ 59,50 sob taxa fixa vs US$ 100,00 no swing; teto de 1%: US$ 67,60), quebrando o teto de 0,1% só no evento grande, ou taxa fixa inegociável? Preço único por época? Limiar/`k` só após o M4? Decidir junto com o pacote §10 e a Tese 4.

- [ ] **Tese 31 (front-running):** defesa com atraso fora (ALEAT/TWAP7 vencem o volátil US$ 61.684,55/US$ 62.818,53 acima da régua, mas perdem do FIXO em toda tendência — aposta de regime), ou janela curta de sorteio? Acima de limiar de `q`, leilão/RFQ (emboscada US$ 38.041,87 vs FIXO US$ 35.406,59; lateral US$ 93.075,26 abaixo do FIXO) ou fluxo privado (volátil US$ 57.935,46), ou previsibilidade pública inegociável? Limiar/grades só após M4+M9? Decidir junto com o pacote §10 e a Tese 4.
- [ ] **Tese 32 (contrato inverso):** a identidade "lastreado em BTC" vale cotar venue inversa coin-margined (fronteira ~+98% com `mm = 1%` mantendo colateral/resgate em BTC, sem despeg nem swap; emboscada/spike +60% zera o linear2 e deixa o inverso2 em US$ 39.152,99/US$ 97.567,75), ou o pacote USDC já resolveu o C1? Custódia da margem em BTC em venue provavelmente centralizada (KYC, ADL) é aceitável em alguma forma ou inegociável? Cotar funding/taxa/`mm` reais (o carry dobrado da tabela é grade assumida) antes de decidir? Decidir junto com o pacote §10 e a Tese 4.
- [ ] **Tese 33 (recapitalização contingente):** a defesa intra-semana é para o holder (banda T26 domina: +120% banda US$ 17.479,99 vs recap justo US$ 12.437,30; +200% mata o recap no teto de US$ 90.000 e a banda vive) ou para a franquia/execução (único caminho em que o recap vence é o spike que reverte: US$ 40.519,74 vs banda US$ 33.522,29)? Suspender o −1x para 1,75x na semana do gatilho é aceitável em série nomeada? Cotar provedor standby real (taxa de 2%/ano e desconto de 20% são grades; o standby compra DOWN em distress, não vende seguro neutro) ou arquivar? Decidir junto com o pacote §10, a T26 e a Tese 7.
- [ ] **Tese 34 (âncora TWAP/clamp):** medir o erro real de âncora `e` (spot vs TWAP24 na hora do lote, junto do M9) antes de desenhar defesa — sem wick o CLAMP2 é grátis (= spot ao centavo) e o TWAP puro cobra atraso em tendência (crash US$ 320.433,30 vs US$ 323.097,62), mas wick de ±10–30% é grade de estresse e o `e` real pode arquivar a tese por irrelevância? Se entrar: limiar de 2% reconciliado com a pausa de divergência de 1% da Tese 4 (wick −30% + emboscada +80% mata o spot e o clamp guarda US$ 16.330,64)? Quem fornece o TWAP24? Decidir junto com o pacote §10 e a Tese 4.
- [ ] **Tese 35 (liveness do keeper):** lote permissionless com bounty escalonado desenhado no pacote §10 (única defesa que preserva o −1x: ~0,1% uma vez vs MISS1 zero no +50%/+50% e na emboscada após +10%), ou keeper único basta no início? Teto da recompensa e quem paga? Dead-man FLAT (sobrevive à emboscada com US$ 84.257,40 mas perde no crash e exige quem feche o short) é aceitável? Mint/resgate durante a falha pausa ou precifica com L derivado? Decidir junto com o pacote §10 e a Tese 4.
- [ ] **Tese 36 (reâncora assimétrica):** série defensiva nomeada SO_ALTA com teto de tempo (volátil US$ 92.498,78 vs US$ 58.200,46 e rebote US$ 99.711,77, mas crash pela metade US$ 158.806,90 vs US$ 323.097,62 — exposição decrescente após ganhos, não −1x), ou simétrico ou nada? Teto (4 semanas) e mint com `L < 1` como? SO_QUEDA/limiar sem teto arquivados (morrem no rally lento)? Modelo único de `L(t)` com T17/Tese 7? Decidir junto com o pacote §10.
- [ ] **Tese 37 (coortes transitórias):** mint contínuo é requisito ou lote semanal basta (fungível após +50% compra `L_eff = 1,667x`: continuação US$ 15.757,18 vs transitória US$ 46.851,83; após −50% compra 0,6x de hedge; incumbente resgatado/cobrado sem consentir)? Se contínuo, coorte transitória com fusão na reâncora e mint mínimo pelo custo fixo (US$ 5 = 0,56% num aporte de US$ 900)? Receipt/resgate intra-época como? Decidir junto com o pacote §10, a T23 e a Tese 4.
- [ ] **Tese 38 (loop de composabilidade):** DOWN loopado como colateral reintroduz liquidação fora do vault (LTV 75% liquida numa semana de +11,76% e decai a US$ 445,45 no ano volátil sem liquidar; crash LOOP75 US$ 6.634.119,93 é teto aritmético) — documentar tabela LTV/exposição/limiar e listagem negociada só conservadora com oráculo ciente do desconto, ou restringir transferência quebrando o ERC-20? Decidir junto com o pacote §10 e a Tese 4.
- [ ] **Tese 39 (hedge de carteira):** o comprador-alvo é o holder de BTC que não quer vender? O DOWN parado é aposta convexa (crash US$ 345.974,42, rebote US$ 99.687,39 sobre carteira de US$ 180.000), não seguro; o rebalanceado reproduz vender (crash H100 US$ 181.059,08) mas exige buffer além do nocional e ajuste semanal no lote — serviço de rebalanceamento no desenho ou só documentação? `h` 50% ou 100%? Decidir junto com o pacote §10 e a T23.
- [ ] **Tese 40 (desconto secundário):** liquidez prometida só no lote semanal ou intra-época também? Entre lotes o desconto de equilíbrio `r2* ≈ d/L` é +1,63% após +50% e +14,71% após −50% a `d = 5%` (esperar US$ 134.865,00 vs vender a 5% US$ 128.250,00 no plano pós-queda; emboscada zera quem espera) — declarar com tabela publicada, market maker comprometido com teto cotado, ou resgate contínuo com coorte (T37)? Decidir junto com o pacote §10, a T23 e a T37.
- [ ] **Tese 41 (cesta multi-ativo):** série separada DOWN-CRYPTO ou −1x BTC e ponto? Sincronizado a cesta é o BTC puro ao centavo (US$ 58.200,46 no volátil); ela só diversifica o salto idiossincrático (BTC +100%/ETH +20%: puro zero, estática US$ 37.493,67) ao custo de metade do crash só-BTC (US$ 208.403,30 vs US$ 323.097,62) — pesos, estática/rebalanceada, resgate em quê, correlação extrema medida no M9 antes? Decidir junto com o pacote §10 e a T26.
- [ ] **Tese 42 (corrida sob impairment):** regra de impairment no pacote §10 (pausa simétrica de mint/resgate + marcação do haircut + lote pro-rata) ou resgate a NAV publicado sem cláusula de perda? Sem marcação, `h = 20%` e `q = 50%` pagam 100 a quem corre e deixam 60 a quem fica (pro-rata 80), e `q = 80%` zera quem fica; gate de 25% só limita a 73,33 e sem reconhecimento só atrasa. Quem declara/marca `h`, prazo máximo de pausa, short ligado ou fechado na pausa? Decidir junto com o pacote §10, a Tese 4 e a T30/T40.
- [ ] **Tese 43 (capacidade/teto de mint):** teto de mint como parâmetro ou crescimento livre com carry degradando em silêncio (impacto da liquidação cheia iguala o funding a NAV ≈ US$ 24,5 mi na grade; ano plano do holder US$ 83.910,55 a US$ 90 mi)? Teto fixo ou fração do ADV/OI, excedente em fila ou rejeitado? Ajuste só do delta antes de escalar (corta o arrasto ~31,6x)? Medir `A`/ADV no M4 antes do número? Decidir junto com o pacote §10, a T20 e a T30.
- [ ] **Tese 44 (ADL):** keeper reabre o short fora do lote ao detectar ADL (rehedge restaura o crash −50% a US$ 134.995,27 por US$ 4,73 de taxa, se executar) ou só no lote (ADL 50% a −30% deixa US$ 126.000,00; ADL total cedo a −10%, US$ 99.000,00)? Regra de ADL/fundo de seguro como critério de venue no M4? Duas venues como defesa (corta a perda pela metade)? Truncagem declarada ou fundo de seguro até teto? Decidir junto com o pacote §10, a Tese 4, a T27 e a T35.
- [ ] **Tese 45 (colateral misto):** o pacote §10 vira escolha de α (fração em wBTC; payoff idêntico p/ todo α) em vez de sim/não — α≤0,25 pela fronteira (+80%, sobrevive a +70% com US$ 27.000,00; α=0,5 fronteira +66,67% sobrevive a +60% com US$ 36.000,00) ou α≈0,57 pelo minimax de despeg (pior despeg isolado −5,65% do NAV, US$ 84.913,04, mas fronteira +63,89%)? Lastro parcial em BTC sustenta a identidade ou ela exige α=1? Medir desconto wBTC/BTC em estresse e margem cross no M4 antes de fixar α (desconto de 10% é grade)? Decidir junto com o pacote §10 e a Tese 7.

- [ ] **Tese 46 (tranche júnior):** proteção de primeira perda interessa ou a fronteira do pacote §10 basta? Sem reposição (b=0,25: salto +100% deixa US$ 23.453,32 vs zero, prêmio grade US$ 2.363,96/ano no plano) cotado como opção junto da T15 no M4, ou arquivar até existir provedor? Reposição a prêmio fixo arquivada (júnior absorve US$ 859.815,87 no volátil — arbitragem, não produto)? Júnior com participação no ganho é aceitável? Decidir junto com o pacote §10, a T15, a T25 e a T33.
- [ ] **Tese 47 (basis mark/index):** NAV de mint/resgate pela equity/mark da venue ou pelo oráculo com pausa por tolerância de `|Δb|` (gap de US$ 6.750,00, 7,5% do NAV, na semana de +50% com beta+10)? Fronteira publicada "no mark da venue" (beta+10: +84,43% no index, salto de +85% zera onde o pacote deixa US$ 14.142,06) ou +100% do oráculo com ressalva? Medir `Δb`/beta no M4/M9 ou grade basta? Beta positivo grande: reduzir short (Tese 7) ou aceitar a fronteira do mark? Decidir junto com o pacote §10, a Tese 1, a T34 e a T42.
- [ ] **Tese 48 (prova do hedge):** qual `L` máximo entre o hedge faltar e alguém saber (contínuo/semanal/mensal/sem prova — no crash, prova em 1 sem termina em US$ 293.525,80 vs 4 sem em US$ 220.081,66; sem prova, lastro real de 27,86¢ por dólar publicado)? Legibilidade da posição vira critério de venue no M4? Prova vencida pausa mint/resgate? Resíduo de morte publicada com caixa vivo (US$ 90.000,00 no salto de +100%) é do detentor? Decidir junto com o pacote §10, a Tese 4, a T42 e a T43.
- [ ] **Tese 49 (oráculo parado):** idade máxima do print vira parâmetro declarado ao lado da divergência de 1% (ambos congelados = sem pausa: US$ 1.800,00 no episódio de +20%, US$ 4.500,00 no de +50%, f = 10%)? Print vencido pausa mint e resgate, só resgate (o lado que drena: +90% real, 10% do supply leva os US$ 9.000,00 inteiros e quem fica fica com zero) ou fila até o próximo print? Pausa falsa em mercado parado é aceitável? Medir heartbeat/fonte comum dos feeds no M4 antes do teto? Decidir junto com o pacote §10, a Tese 4, a T34, a T40 e a T42.
- [ ] **Tese 50 (ponte e margem presa):** buffer local `b` entra no desenho de ponte do M7 (sem arrasto nos caminhos normais; fronteira cai para `1−b`)? Piso `b·NAV` só existe sem recurso — salto de +100% deixa US$ 18.727,25 a `b = 0,2` e US$ 46.818,11 a `b = 0,5` se a margem for isolada sem recurso, e colapsa no pacote se houver recurso: promessa vendável ou defesa interna? Ponte parada com resgate de 50%: `b = 0,2` paga US$ 18.000,00 agora, `b = 0` paga zero. Mint precifica só com margem pousada (gap de trânsito de −US$ 1.800,00 no episódio grade)? Medir recurso/manutenção/latência no M4/M7 antes de fixar `b`? Decidir junto com o pacote §10, a Tese 4, a T27, a T40 e a T42.

- [ ] **Tese 51 (margem de manutenção):** fronteira publicada como função do `mm` da venue (`r* = (1−mm)/(1+mm)`: `mm = 5%` → +90,48%, 10% → +81,82%, 25% → +60,00%) ou +100% como teto "mm=0"? Liquidar no limite trunca (salto +100%: `mm10` US$ 17.024,77, `mm25` US$ 37.454,49 vs zero), mas em gap zera igual, e a liquidação olha o pico intra-semana (+90%/−50% fecha −5% e o `mm10` termina em US$ 17.024,77 vs US$ 98.389,38 do pacote). Hike de `mm` liquida sem o preço andar (a +60% a razão é 25,00%); tier pós-crash corta a fronteira de +98,02% para +81,82%. Medir tabela/tiers/hike/taxa no M4 antes de publicar a fronteira? Decidir junto com o pacote §10, a Tese 7, a T32, a T43, a T44 e a T50.
- [ ] **Tese 52 (transferência direta/doação):** ataque de inflação não paga (short aberto: preço parado em US$ 100,10, atacante perde 10 BTC p/ o seguro; por saldo, 18 decimais matam o arredondamento, −0,0091 BTC), mas o engano de 1 BTC minta 0 e só vira 1,0010 BTC de seguro no resgate total, sem volta automática; pós-`emergencyClose` a doação dobra o preço p/ incumbentes (US$ 200,20) e o próximo mint cai à metade. Documentar doação ao seguro + sweep visível do excesso, ou resgate ao remetente com timelock? Decidir junto com o pacote §10 e a T42.
- [ ] **Tese 53 (custo fixo por lote/NAV mínimo):** custo fixo gás+keeper nunca precificado; a NAV US$ 90 mil o pacote semanal a F=50 adiciona 2,8889%/ano (quase o triplo do proporcional −1,55%/ano), diário a F=5 custa 2,0278%/ano de fixo, tranches da T23 pagam 1,73 pp/ano a mais que o lote único a F=5, recompensa de keeper de 0,1%/lote (US$ 90) não cobre F=500, e F=500 semanal zera o vault em 3,46 anos com BTC parado. Medir F no M4 e declarar NAV mínimo como função de F? Decidir junto com o pacote §10, a T17, a T23, a T35 e a T43.
- [ ] **Tese 54 (depeg do colateral × BTC):** shortfall `d·P` — 10% de desconto do wBTC vale 3,33% do NAV publicado no crash de −50% e 30,00% na alta de +50%, fronteira de morte +81,82% (não +100%), corrida de resgate só paga na alta (+US$ 900 vs −US$ 900 no crash, fluxo de 10%), mint barato extrai US$ 891 ao preço publicado, e o oráculo BTC/USD não vê a base wBTC/BTC. Medir a base no M4/M9 e pausa de mint por base? Decidir junto com o pacote §10, a T40, a T42, a T45 e a T51.

- [ ] **Tese 55 (congelamento pelo emissor):** ninguém congela o DOWN, mas o emissor do colateral pode imobilizar o lastro — φ=100% (um endereço) é US$ 90.000 publicados sobre US$ 0 líquidos, e o crash de −50% só eleva o preso para US$ 135.000; corrida ao preço publicado extrai US$ 22.500 (φ=50%) a US$ 8.100 (φ=10%) a ρ=0 e zera quem fica em qualquer φ; ρ=100% vira corrida só de liquidez; mint aberto subsidia incumbentes em US$ 4.090,91 por fluxo de 10%. Regra sob congelamento (pausa total vs pro-rata in-kind), saldo dividido como teto de φ e verificação por ativo no M4? Decidir junto com o pacote §10, a T27, a T42, a T45 e a T54.

- [ ] **Tese 56 (direitos acessórios do lastro):** ganho acidental (fork/airdrop/pontos) sem regra de propriedade — W=10% não contado faz quem resgata doar (50% do supply transfere US$ 4.500, quem fica a US$ 120,00; 90% deixa os últimos a US$ 200,00), mint antes de W fixo dilui (10% extrai US$ 818,18; W proporcional ao saldo não dilui ninguém), contar a face com haircut de 50% recria a corrida (resgate 10% extrai US$ 450), venue/custodiante retendo custa os US$ 9.000 inteiros, e W ao seguro estende a fronteira para +110%. Regra de propriedade/contagem declarada e repasse verificado no M4? Decidir junto com o pacote §10, a T22, a T40, a T42 e a T55.
- [ ] **Tese 57 (janela de migração de venue):** mover o short com o vault vivo deixa delta 0 (fecha antes) ou delta −2 (abre antes) — erro de US$ 9.000 a BTC ±10% nos dois, mas só o overlap mata (fronteira +50%, shortfall bruto US$ 18.000 a +60%) e pede segunda margem (capital pré-posicionado ou 45/45 com perna 2x); tranches dividem o erro por k (US$ 900 a k=10), migrar no settle semanal zera a taxa incremental (contra US$ 54), janela presa domina (gap 7d a −10%/dia: −US$ 46.953,28 vs alvo). Sequência padrão, k, pausa de fluxo e prazo máximo com aborto declarados? Decidir junto com o pacote §10, a Tese 4, a T23, a T27, a T35 e a T50.
- [ ] **Tese 58 (chave owner comprometida):** extrair é limitado (`setVault` travado, taxa máx. 10 bps captura US$ 81 no fim de jogo, saque direto só do seguro — US$ 4.500 na grade de 5% do NAV; pause+compra a −25% rende US$ 2.241), destruir não (pause+renounce trava US$ 90.000, perda de US$ 81.000 na grade de recuperação de 10%; `emergencyClose` a BTC −50% entrega US$ 90.000 vs US$ 135.000; rebalance do owner 10/dia×7d queima US$ 13.933,52 se re-liquidar, M4). Matriz de poderes por camada declarada (valor = multisig+timelock, pause com expiração automática, guard no rebalance do owner)? Decidir junto com o pacote §10, a T35, a T40 e a T57.
- [ ] **Tese 59 (DOWN perdido/supply fantasma):** perder DOWN não beneficia ninguém (fantasma no `totalSupply`, preço parado em US$ 100,00, prêmio de escassez limitado a US$ 100,10 pelo mint) — λ=10% prende US$ 9.000 seguindo o NAV (US$ 13.500 a BTC −50%), λ=25% superestima o float por 1,33x, ativos saindo todos deixam vault fantasma com short 2x e keeper a US$ 260–2.600/ano, perda de 1,0%/ano × 10 anos acumula US$ 8.605,61 presos; sweep de inatividade entrega os US$ 9.000 aos restantes (preço US$ 111,11) ou confisca o dormente, prova de vida a F=5 custa 5,00% de saldo de US$ 100. Destino do DOWN perdido declarado (preso/sweep/encerramento com resgate do seguro, prazo, regra do relógio, exceção p/ contratos)? Decidir junto com o pacote §10, a T38, a T40, a T43 e a T53.
- [ ] **Tese 60 (denominação):** a unidade de US$ 100 deriva — BTC +1,0%/dia leva o DOWN a US$ 2,55 em um ano e a US$ 1 em 458 dias, BTC −1,0%/dia infla a US$ 3.778,34 em um ano, arrasto de 0,30%/dia chega a US$ 1 em 1.533 dias com BTC parado (pacote §10: US$ 98,45 após um ano), tick de US$ 0,01 é 10,00% do preço a US$ 0,10; corrigir depois é migração de token (fantasma T59), decidir antes é papel (cada 10x no preço inicial compra 229 dias a +1%/dia). Política declarada: nunca split, banda de redenominação com migração, ou preço inicial maior? Decidir junto com o pacote §10, a T38, a T40 e a T59.
- [ ] **Tese 61 (fase da âncora):** o "dia" é escolha de relógio e a fase decide — ida e volta dentro do dia deixa US$ 100, spike +50% cortado no topo US$ 66,67, crash −50% cortado no fundo US$ 0 (morte com o BTC de volta ao início); fase uniforme de excursão 12h espera US$ 50,00 no crash; coortes defasadas 2/4/24 diluem para US$ 50,00/75,00/95,83 ao preço de N lotes (T53) e fragmentação (T40). Hora da âncora e critério, regra de atraso do keeper, coortes ou fase única, medição por fase no M9? Decidir junto com o pacote §10, a T31, a T34, a T35 e a T37.
- [ ] **Tese 62 (liquidez secundária/AMM):** o LP fica short do inverso — IL de −2,02% (−US$ 2.272,96) a DOWN US$ 150 e −5,72% (−US$ 3.860,39) a DOWN US$ 50 num pool de US$ 90.000, −42,50% a DOWN US$ 10 (a deriva T60 impede o IL de se desfazer); só vendas até ~US$ 45 batem o resgate de 0,10%, saída de US$ 9.000 desconta 16,67% e exigiria pool 99,9x o NAV para custar ≤0,10%; equilíbrio do LP pede volume de 4,29–85,79x o pool por movimento de ±50%; POL do seguro queima 4,29% do fundo no dia +50%. Saída prometida é só o resgate, incentivo a LP orçado ou não, POL proibido por padrão? Decidir junto com o pacote §10, a T40, a T43 e a T53.
- [ ] **Tese 63 (fatiamento da taxa):** a taxa de resgate com piso em sats era contornável — fatias de 999 sats pagavam zero a 10 bps, fatiar 1 BTC em 100.101 chamadas apagava US$ 90 de taxa; economia por chamada extra limitada a 1 sat (gas de equilíbrio US$ 0,000899/chamada). Correção aplicada nesta rodada: taxa com teto (ceil) nos dois lados, fatiamento passa a pagar 100.101 sats, resgate mínimo 2 sats brutos, teste novo (139 passed). Manter o ceil ou taxa em DOWN? Ticket mínimo além dos 2 sats? Lote pode fatiar? Poeira para quem? Decidir junto com o pacote §10, a T30, a T40 e a T43.
- [ ] **Tese 64 (erro de oráculo dentro da banda):** a banda de 1% é calibrada em preço, não em NAV — amplificação `x/(2−x)`: 1% de preço vira 3% de NAV em x = 1,5, 19% em x = 1,9, 199% em x = 1,99; resgate f = 10% na borda extrai US$ 180 constantes (20,00% do NAV verdadeiro em x = 1,99), resgate total em x = 1,99 paga US$ 2.700 contra NAV de US$ 900, rebalance em x = 1,9 cristaliza −19,00%/+18,81% permanente, morte falsa a partir de x = 1,9802 (NAV verdadeiro US$ 1.782,18) e morte mascarada em x = 2 paga US$ 1.800 inexistentes; keeper pontual no desvio de 5% limita a amplificação a ~1,11x. Teto em erro de NAV com banda escalada por x + guarda de terminal, ou banda fixa declarada? Decidir junto com o pacote §10, a Tese 4, a T34, a T35 e a T49.
- [ ] **Tese 65 (vault zumbi/externalidade da saída):** o custo fixo por lote não encolhe com o resgate — a F = US$ 5/semana, saída de 99% deixa NAV de US$ 989,10 pagando 26,2865%/ano de fixo e zerando em 3,80 anos com BTC parado; a taxa retida de 10 bps pré-financia no máximo ~18 semanas; a recompensa do keeper de 0,1% para de cobrir F após saída de 94,54% (F = US$ 5) ou 44,49% (F = US$ 50); internalizar um ano de fixo exige taxa de saída de 29–58 bps, acima do teto; piso de wind-down (drag = 1,55%/ano) é NAV de US$ 16.774,19 a F = US$ 5. Wind-down declarado com prazo de cura, taxa internalizante, ou inanição declarada? Decidir junto com o pacote §10, a T30, a T35, a T42 e a T53.
- [ ] **Tese 66 (realimentação do fluxo):** o delta do rebalanceamento é pró-cíclico e exato — |trade| = k·NAV·|r|, k = 4 no base e k = 2 no pacote §10; a η = 0,10/ADV US$ 2 bi, A = 1,0183 a NAV US$ 90 mi e 1,2195 a US$ 900 mi, rally exógeno de +82% já mata a US$ 900 mi, A² = 1,4872; teto A ≤ 1,01 é NAV US$ 49,5 mi (~US$ 29,8 mi p/ A ≤ 1,05 no estresse ADV/4, η = 0,20). Orçamento de amplificação no teto de mint, execução fatiada e delta-only no adapter? Decidir junto com o pacote §10, a T31, a T35 e a T43.
- [ ] **Tese 67 (governança/supply elástico):** se DOWN votar, controle é alugável — mintar a maioria custa US$ 179,91 em taxas (flash loan US$ 260,91 na grade de 9 bps) contra US$ 45.000 da compra, que cai para US$ 22.500 após BTC +50%; timelock sozinho não defende, lock expõe ao −1x (US$ 9.000 num dia de +10%), poder ponderado limita o dia 1 a 3,23%, sem quorum turnout de 10% cai por US$ 18,19. Qual ativo vota (DOWN ponderado+quorum / token separado / multisig permanente)? Decidir junto com a T58, o pacote §10 e a Fase 3.
- [ ] **Tese 68 (DOWN como colateral/loop):** loop recursivo leva a −2x a −4x, mas dívida em BTC + colateral inverso liquidam a +25,93% (LTV 50%), +13,33% (65%) e +6,25% (75%) — dívida em USD aguentaria +41,18/+23,53/+11,76%; sobreviver ao dia +50% exige LTV ≤ 28,33%; BTC −50% paga 2,50–4,50x; cascata de loopers a 30% do supply empurra o BTC +2,70% a NAV US$ 900 mi (T66). Publicar r*(λ)/LTV máximo e declarar o loop fora da promessa? Decidir junto com a T40, a T62, a T66 e o pacote §10.
- [ ] **Tese 69 (hedge de receita futura):** trava 1 dia exato (US$ 90.000 a ±50%), mas é long gamma financiado com 100% do nocional — sangra US$ 7.889,66 em 10 dias laterais, custo de oportunidade de 4,00%/ano contra margem de perp na grade, e receber 0,5 BTC com hedge cheio deixa US$ 22.500 na alta de 50%. Documentar com dimensionamento pela receita mínima? Decidir junto com a T39, a T40 e o pacote §10.
- [ ] **Tese 71 (hedge cruzado de altcoin):** h = beta zera o fator, mas são US$ 108.000 de DOWN p/ US$ 90.000 de altcoin (capital US$ 198.000), só 59,02% da variância é removível na grade central, eps −30% fecha −13,64% com ou sem crash, lateral ±10% 10d sangra −5,28% (equilíbrio +48,36 bps/dia de funding) e beta saltando p/ 1,8 na cauda fecha US$ 171.000. Documentar como hedge do fator BTC com tabela de basis risk? Medir beta real (M9) antes? Produto irmão −1x ETH? Decidir junto com a T39, a T41 e o pacote §10.
- [ ] **Tese 72 (venda de variância):** E[log DOWN] ≈ −mu − sigma²/dia; arrasto anual −13,58% a sigma=2%/dia e −28,00% a 3% (mu=0); equilíbrio f*=sigma²/2, +3 bps/dia implica vol de 2,45%/dia e +1,5 bps/dia só 1,73%/dia. Publicar sigma de equilíbrio sqrt(2f) ao lado do NAV? Gate da T29 vira funding vs variância realizada? Nomear venda de variância no whitepaper? Decidir junto com a T15, a T29 e o pacote §10.
- [ ] **Tese 73 (tamanho/Kelly):** w\* = a/sigma²; com mu=0 só sigma=2%/f=+3bps justifica w=1, sigma=3%/f=+3 pede w\*=0,167 (+0,46%/ano contra −10,37% em w=1), sem prêmio w\*=0 em qualquer sigma, e 1 bp/dia de erro em mu move w\* de 0,25 a sigma=2%. Publicar w\* implícito ao lado do NAV? Invólucro de fração constante com banda? Nomear no whitepaper? Decidir junto com a T39, a T70, a T72 e o pacote §10.
- [ ] **Tese 70 (dólar sintético 50/50):** BTC+DOWN rebalanceado diariamente é bruto-exato (US$ 90.000 a −50%, +50% e +100% num dia) com arrasto de taxas de 0,72%/ano a |r| = 2%, mas o carry líquido é o funding (+11,57%/ano a +3 bps/dia, −10,37%/ano a −3), as duas pernas são wBTC (depeg de 13% custa 13% cheios) e o produto morre no dia de +100%. Documentar como caixa sintético com tabela de funding, nunca como stablecoin? Decidir junto com a T39, a T54/T55 e o pacote §10.
- [ ] **Tese 74 (reserva anti-liquidação):** C = L/2 em DOWN apaga o preço de liquidação (US$ 0 contra US$ 30.000 do caixa e US$ 48.000 do +BTC, dívida de US$ 45.000/LT 75%); crash −10%/dia × 10 fecha patrimônio de US$ 44.740,27 contra US$ 8.881,06 do caixa; prêmio é arrasto na alta (US$ 11.250 num dia de +50%) e decay (reserva US$ 17.086,32 após 30 dias de lateral; top-up obrigatório, juros sobem o C necessário); reserva fora do protocolo não entra no LTV e perder a corrida custa US$ 2.250 na grade. Produto nomeado com escrow/keeper ou colateral com haircut, ou só tese? Decidir junto com a T15, a T39, a T68 e o pacote §10.
- [ ] **Tese 75 (DOWN como colateral de CDP):** espelho de um dia exato (liquida a BTC +33,33% contra −33,33% do CDP de BTC, dívida de US$ 45.000/LT 75%), mas o caminho quebra: rally +10%/dia liquida em 3,85 dias, lateral volátil liquida com BTC parado (44,19 dias a ±10%; 169,89 a ±5%), juros+decay liquidam em 673 dias, e a cascata compra BTC na alta acoplando ao estresse do vault; sobreviver 90 dias de lateral limita LTV inicial a 60,50%/32,84%. Apoiar listagem com haircut por horizonte, ou desencorajar? Decidir junto com a T40, T62, T66, T68, T70 e o pacote §10.
- [ ] **Tese 76 (short de DOWN):** long alavancado que coleta o decay (+12,03% em 30 dias de lateral ±10% com BTC parado), autodesalavanca na alta (1,09x após +10%/dia × 10; US$ 334.464,70 contra US$ 557.256,28 do reset) e liquida na queda (LT 75% em 4,04 dias de −10%/dia); borrow de equilíbrio σ² − 2f é negativo a σ = 2% com funding de +3 bps/dia, e o squeeze só é limitado pelo mint enquanto ele estiver aberto. Publicar o borrow de equilíbrio e o aviso de deriva da alavancagem? Decidir junto com a T40, T62, T68, T72, T75 e o pacote §10.
- [ ] **Tese 77 (DCA em DOWN):** aporte periódico é metade do relógio (51,67% de exposição média; queda −2%/dia: DCA US$ 124.138,32 contra US$ 163.022,54 do único), crash cedo paga US$ 91.500 contra US$ 135.000 do crash tarde, e no lateral a fase do calendário inverte o sinal (±2%: +0,39% numa fase, −1,58% na outra, único −1,17%). Publicar a tabela honesta se houver aportes programados? Frequência que dilua o custo fixo? Decidir junto com a T53, T61, T63, T69, T72, T73 e o pacote §10.
- [ ] **Tese 78 (regras de saída):** stop de 20% sai a −21,53% (overshoot diário), no gap de +50% qualquer stop sai a US$ 45.000 igual a segurar, no lateral é temporizador de decay (24,32 dias a ±10%/dia) e no V trava US$ 70.624,51 onde segurar fecha US$ 89.461,51; como hedge, desliga a proteção antes do crash (US$ 127.695,39 contra US$ 163.007,64). Publicar a tabela honesta se houver material de saída? Aviso no material de hedge? Decidir junto com a T15, T61, T69, T72, T73 e o pacote §10.

- [ ] **Tese 79 (LP em AMM):** LP DOWN/USDC é meio DOWN mais short de volatilidade e zera inteiro no dia de +100% (US$ 0 contra US$ 45.000,00 do hold); LP DOWN/BTC destrói o hedge da T70 nos dois sentidos (US$ 77.942,29 contra US$ 90.000,00 a BTC ±50%); LVR a σ = 5%/dia é 11,41%/ano do pool (turnover de equilíbrio de 10,42%/dia a 30 bps, grade) e quadruplica no par com BTC. Incentivar só DOWN/USDC mostrando o zero, ou nenhum incentivo? Decidir junto com a T40, T62, T70, T72 e o pacote §10.
- [ ] **Tese 80 (staking das taxas):** rendimento é reciclagem do fluxo — pagar o arrasto da T72 pede turnover de 40%/dia a σ = 2%/dia e 10 bps (250%/dia a σ = 5%/dia); APY de 20,02%/ano é só 10% travado sobre a mesma receita; dia de +50% travado custa 1.732,87 dias de rendimento. Taxa integral para seguro/keeper, ou staking com turnover/fração/cauda publicados? Decidir junto com a T22, T30, T53, T65, T72 e o pacote §10.
- [ ] **Tese 81 (DOWN vs put comprada):** a put é seguro (perda teto no prêmio de US$ 5.893,13 a σ = 3%/dia, 6,55% do nocional) e o DOWN é posição simétrica que compõe (crash −50%: DOWN ganha US$ 45.000,00 contra US$ 39.106,87 líquidos da put; alta +50%: DOWN perde US$ 45.000,00, 7,64x o prêmio; tendência −2%/dia ×30: DOWN US$ 163.022,54 contra US$ 40.906,41 de intrínseco; um prêmio = 75,25 dias de decay). Material de hedge mostra a put ao lado? Perda limitada é outro cliente/produto ou série com teto? Cotar prêmio real com skew (M4) antes da régua? Decidir junto com a T15, T39, T69, T72, T73 e o pacote §10.
- [ ] **Tese 82 (DOWN vs short perp direto):** um dia é empate exato e a ida e volta do perp é mais barata na grade (US$ 81,00 taker contra US$ 180,00 mint/resgate); o reset compõe na tendência (−2%/dia ×30: DOWN US$ 163.022,54 contra perp US$ 130.906,41; +2%/dia: US$ 49.093,59 contra US$ 16.977,46) e sangra no lateral (perp US$ 90.000,00 contra DOWN US$ 68.345,29 a ±10%/dia); funding de equilíbrio σ²/dia, o dobro do vault (T72); margem de 20% libera 80% do capital mas liquida no dia 1,91 de +10%/dia. Mostrar o perp ao lado? Defender 10 bps ou baixar p/ 5? Cliente sem acesso a margem é o público? Decidir junto com a T39, T69, T72, T73, T81 e o pacote §10.
- [ ] **Tese 83 (DOWN + call comprada):** um dia é paridade exata com a put (crash −50%: P&L US$ 39.106,87; alta +50%: −US$ 5.893,13), mas em 30 dias o reset torna o combo longo de tendência nos dois sentidos (−2%/dia: US$ 67.129,41 contra US$ 35.013,28 da put; +2%/dia: US$ 26.223,00 contra −US$ 5.893,13) e curto de lateral (−US$ 27.547,85 a ±10%/dia, 4,67x o prêmio); capital comprometido US$ 95.893,13 (106,55% do nocional, 16,27x o prêmio). Mostrar como posição longa de tendência, nunca como seguro? Régua para série com teto (T81)? Decidir junto com a T15, T39, T69, T72, T73, T81, T82 e o pacote §10.
- [ ] **Tese 84 (collar sobre o DOWN):** vender put não financia o teto — a put −10% paga 37,46% do prêmio da call e custo zero exige vender a put ATM, o que zera o payoff de um dia (crash −50%: P&L US$ 0,00) e deixa só a convexidade do reset (±2%/dia ×30: +US$ 32.116,13 nos dois sentidos; lateral ±10%/dia: −US$ 21.654,71); collar a 81.000 capa o crash em US$ 5.314,58 contra US$ 39.106,87 da T83 e a margem cash-secured leva o capital a 194,09% do nocional. Fechar a família de opções com esta régua? Série com teto cobra prêmio explícito? Decidir junto com a T15, T39, T69, T72, T73, T81, T82, T83 e o pacote §10.
- [ ] **Tese 85 (DOWN + straddle comprado):** num dia o combo é exatamente 2 puts por paridade (crash −50%: P&L US$ 78.213,74; alta +50%: −US$ 11.786,26, onde o straddle sozinho ganharia US$ 33.213,74) — o DOWN mata o lado de alta do straddle e dobra o de queda, equilíbrio −6,55% na queda contra +113,10% na alta; em 30 dias o reset soma a convexidade da T84 na tendência (+US$ 32.116,13 sobre as 2 puts) e subtrai o decay no lateral (−US$ 33.440,98 a ±10%/dia); capital 113,10% do nocional e rolagem de 157,15%/ano na grade. Mostrar como 2 puts com capital extra, não como volatilidade? Série de volatilidade nasce direcional? Decidir junto com a T15, T39, T69, T72, T73, T81, T82, T83, T84 e o pacote §10.
- [ ] **Tese 86 (DOWN + strangle comprado):** strikes ±10% barateiam o prêmio 58,38% (US$ 4.904,97) mas criam zona morta de alta — entre +10% e +100% num dia o combo perde US$ 13.904,97 constantes, mais que os US$ 11.786,26 da T85, e o equilíbrio piora nos dois lados (−7,72%/+115,45%); a economia de US$ 6.881,30 só aparece onde as opções expiram sem valor (lateral ±10%/dia: −US$ 26.559,68 contra −US$ 33.440,98) e em tendência o combo fica US$ 2.118,70 atrás; capital 105,45% do nocional, rolagem 65,40%/ano na grade. Mostrar como aposta de lateral, não volatilidade barata? Decidir junto com a T15, T39, T69, T72, T73, T81, T82, T83, T84, T85 e o pacote §10.
- [ ] **Tese 87 (DOWN + strangle vendido):** vender o strangle da T86 recebe US$ 4.904,97 e financia o decay calmo (4,66x a ±2%/dia) mas só 22,65% do violento (±10%/dia), capa qualquer queda de um dia além de −10% em US$ 13.904,97 (crash −50%: contra +US$ 45.000,00 do DOWN sozinho) e descapa a alta (+50%: −US$ 76.095,03; patrimônio zero a +55%; +100%: −US$ 166.095,03); equilíbrio +5,45%, prêmio bruto 65,40%/ano antes de payoffs. Registrar que vender volatilidade vende o próprio produto? Decidir junto com a T15, T39, T69, T72, T73, T81, T82, T83, T84, T85, T86 e o pacote §10.
- [ ] **Tese 88 (DOWN + iron condor):** comprar as asas ±20% sobre o strangle vendido da T87 custa US$ 1.618,74 (33,00% do prêmio), prêmio líquido US$ 3.286,23; fora das asas o combo é o DOWN sozinho menos US$ 5.713,77 (crash −50%: +US$ 39.286,23 contra +US$ 13.904,97 da T87), mas a alta extrema perde US$ 95.713,77 com teto — patrimônio de −US$ 9.000,00, piso zero quebrado sem margem extra — e o financiamento do decay cai para 15,18% no lateral ±10%/dia; equilíbrio +3,65%, anualizado bruto 43,82% antes de payoffs. Mostrar como a forma honesta de vender volatilidade? Decidir junto com a T15, T39, T69, T72, T73, T81, T82, T83, T84, T85, T86, T87 e o pacote §10.
- [ ] **Tese 89 (DOWN + asas assimétricas):** só a asa put (US$ 530,40, 10,81% do prêmio vendido) devolve o crash melhor que o condor inteiro (+US$ 40.374,57 contra +US$ 39.286,23 da T88), prêmio líquido US$ 4.374,57, decay coberto a 20,20% no lateral ±10%/dia — mas a call vendida fica nua (patrimônio zero a +55% num dia, +100% −US$ 166.625,43); só a asa call (US$ 1.088,34, 2,05x) mantém o crash capado em +US$ 12.816,62 e ainda deixa patrimônio de −US$ 9.000,00 na alta extrema: a asa cara compra teto, não piso, e parte da assimetria é convenção de strike aritmético (asa log-simétrica de US$ 75.000 custa US$ 906,95 e melhora o crash p/ +US$ 42.998,01). Declarar qual cauda está segurada/nua em qualquer material? Decidir junto com a T15, T39, T69, T72, T73, T81, T82, T83, T84, T85, T86, T87, T88 e o pacote §10.
- [ ] **Tese 90 (frequência do reset):** mesmo caminho, três relógios — ida e volta intradiária de +10% por 30 dias: diário parado em US$ 90.000,00, 12h em US$ 51.900,87; tendência suave compõe ao contrário (semanal pior nos dois sentidos, 94,20%/92,40% do diário; limite contínuo é o inverso puro); alta suave de +100% num dia: horário US$ 44.081,79 contra zero do diário, mas gap de +50% liquida qualquer frequência; custo cresce com √frequência (horário 4,90x o diário). Frequência vira parâmetro medido com série real (M9) ou o diário segue como ponto declarado? Decidir junto com a T17, T26, T35, T61 e o pacote §10.
- [ ] **Tese 91 (reset parcial λ):** cada reset move só uma fração λ do gap de delta — lateral 30 dias λ=0,5 US$ 81.807,09 (−9,10%) contra US$ 68.345,29 (−24,06%) do λ=1, mas tendência devolve a composição nos dois sentidos e o beta vira defasado (1,1111 após +10%, 0,9091 após −10% em λ=0,5; aposta em reversão, rótulo −1x só em λ=1); crash+recuperação zera o λ=1 e poupa o λ=0,5 (US$ 45.000,00), alta suave +10%/dia mata λ=0,25 no dia 12; giro em tendência não cai (91,43%/100,39% do cheio). λ vira parâmetro medido com série real (M9) ou o reset cheio segue como definição? Decidir junto com a T26, T36, T90 e o pacote §10.
- [ ] **Tese 92 (λ assimétrico):** a catraca de segurança (λ=1 após alta, 0,5 após queda) fica com as duas fronteiras boas — alta suave +10%/dia US$ 3.815,20 como o λ=1, crash+recuperação US$ 45.000,00 como o λ=0,5, lateral US$ 77.758,34 — e vende a composição do crash (−10%/dia: US$ 1.074.988,28 contra US$ 1.570.446,20); a inversa está dominada; gatilho de beta ≥1,25 é gatilho de retorno disfarçado (r ≥ +11,11%), nunca dispara no lateral (US$ 81.807,09) e quase iguala o λ=1 na alta suave (US$ 3.166,59). Catraca/gatilho entra em alguma variante ou o reset cheio segue como definição? Decidir junto com a T26, T36, T90, T91 e o pacote §10.
- [ ] **Tese 93 (λ sob retornos mistos):** sob 2.000 caminhos sintéticos de 90 dias por regime, as medianas diferem por menos de ~1,3% entre regras; a catraca vence o λ=1 em 63,40% (neutro) e 79,10% (alta) dos caminhos, mas só 41,85% na queda; o gatilho ≥1,25 dispara em 0,42% dos dias e vira λ=0,5 disfarçado (1,10 dispara em 8,45%); sobra o giro (57,16%/74,63% do cheio), que em maker vale US$ 28,24/US$ 16,73 por 90 dias. λ parcial segue em consideração como desconto de custo/fronteiras, não de NAV? Decidir junto com a T26, T36, T90, T91, T92 e o pacote §10.
- [ ] **Tese 94 (λ sob autocorrelação):** a φ=0 as medianas quase coincidem (replica a T93); a φ=−0,4 a mediana cai monotonicamente com λ (0,25: +5,43% sobre o λ=1, catraca vence em 99,85% dos caminhos) e a φ=+0,4 o sinal inverte (λ=1 melhor, catraca vence em 2,95%); não há λ interior ótimo — o canto troca com o sinal de φ. A medição do φ real (M9) vira pré-requisito de qualquer λ<1, e sem φ negativo demonstrado o reset cheio fecha a questão? Decidir junto com a T26, T36, T90, T91, T92, T93 e o pacote §10.
- [ ] **Tese 95 (λ adaptativo):** estimar o sinal de φ funciona com |φ| grande e estável (janela 60 empata com o oráculo a φ = ±0,4), mas a φ = 0 a regra de sinal fica em λ = 0,25 em 58,89% dos dias por viés do estimador (limiar −0,15 corta para 3,33%) e na troca de sinal no dia 45 só a janela 30 captura o ganho do oráculo (65,4%/70,6%; janela 60 ~0% na troca para momentum, janela 90 abaixo do λ = 1). M9 mede nível, taxa de troca e φ ≈ 0 antes de qualquer λ adaptativo, com janela curta e limiar obrigatórios? Decidir junto com a T26, T36, T90, T91, T92, T93, T94 e o pacote §10.
- [ ] **Tese 96 (λ contínuo):** λ proporcional a φ̂ nunca chega ao canto onde φ é negativo (captura 86,3% a φ = −0,4 e 33,9% a φ = −0,1, contra 99,5%/76,5% do binário — que sobrevive ao φ pequeno), mas conserta a dose onde φ ≥ 0 (λ médio 0,85–0,93 contra 0,57–0,72 no canto por viés) e ganha a troca para momentum (62,4% contra 53,5%); EWMA dominado. Se λ adaptativo entrar, dose cheia ou proporcional declarada? Decidir junto com a T26, T36, T90, T91, T92, T93, T94, T95 e o pacote §10.
- [ ] **Tese 97 (λ com rampa curta):** rampa de largura 0,10 recupera a captura (97,5% a φ = −0,4, 63,7% a φ = −0,1) com dose intermediária onde φ ≥ 0 (λ médio 0,65–0,79) e trocas equilibradas (66,8%/66,0%); degrau −0,15 tem a melhor dose mas captura só 32,1% a φ = −0,1. Fecha a família na rampa 0,10 como referência para o M9? Decidir junto com a T26, T36, T90, T91, T92, T93, T94, T95, T96 e o pacote §10.
- [ ] **Tese 98 (rampa fina e janela 60):** larguras finas 0,05/0,075 compram ~1 ponto de captura a φ = −0,4 (96,1% contra 94,9%) cobrando dose; janela 60 domina com φ estável (captura 100,0% a φ = −0,4, λ mediano 0,94 a φ = +0,1) mas colapsa na troca de regime (−2,3%/32,6% contra 46,5%/68,7% da janela 30). Fecha a família em rampa 0,10/janela 30 e o M9 mede a taxa de troca? Decidir junto com a T26, T36, T90, T91, T92, T93, T94, T95, T96, T97 e o pacote §10.
- [ ] **Tese 99 (janela dupla):** discordância de sinal φ̂30/φ̂60 como alarme recupera a troca (54,3%/54,3% contra 11,9%/34,7% da janela 60), melhor na troca a cada 30 dias (44,8%), tudo colapsa a cada 15 dias (≤9,8%). Fecha a família na janela dupla p/ o M9, com λ = 1 se a troca for ≤15 dias? Decidir junto com a T26, T36, T90–T98 e o pacote §10.
- [ ] **Tese 100 (troca aleatória/Markov):** com duração média D = 15 aleatória a captura é 32,9% (rampa 30) / 26,8% (dupla), não o colapso ≤9,8% do relógio da T99; a dupla não vence a rampa 30 em nenhum D. Arquiva a dupla, volta a rampa 30 como referência e o M9 mede a distribuição de durações? Decidir junto com a T26, T36, T90–T99 e o pacote §10.
- [ ] **Tese 101 (durações assimétricas):** quem é longo manda — captura da rampa 30 de 3,8% em (15,60) contra 85,4% em (60,15) e 37,0% em (30,90) contra 87,6% em (90,30); prêmio do oráculo US$ 868,37 contra US$ 4.028,74; a dupla ressuscita sob assimetria (19,0%/91,3%). O M9 mede o par (D−, D+) e a decisão λ adaptativo/dupla espera esse par? Decidir junto com a T26, T36, T90–T100 e o pacote §10.
- [ ] **Tese 102 (forma da duração):** mesma média de 30 dias, regularidade cega o estimador — captura da rampa 30 de 45,6% (GEOM) e 50,6% (MISTURA 5/55) contra 5,1% (MIN15), −3,2% (MIN25) e −17,5% (FIXO); prêmio do oráculo estável (US$ 2.251,20–2.521,36). O M9 mede a distribuição (fração de dias em regimes > janela), não só o par de médias? Decidir junto com a T26, T36, T90–T101 e o pacote §10.
- [ ] **Tese 103 (janela curta):** encolher a janela resgata a captura sob duração regular (FIXO −4,9% com janela 30 → 55,2% com janela 10; MIN25 −11,9% → 36,4%; GEOM 48,4% → 63,1%), ao custo de dose (λ médio 0,57–0,58). A janela casa com a distribuição de durações do M9 em vez de ficar fixa em 30? Decidir junto com a T26, T36, T90–T102 e o pacote §10.
- [ ] **Tese 104 (janela mínima e rampa larga):** janela 5 perde nas três formas (captura 42,2%/29,9%/31,5% na largura 0,10) e rampa larga ajuda sem resgatar (até 48,9%/34,4%/38,0%); ótimo interior em 7–10 dias (W7L20 GEOM 58,7%, W10L10 MIN25 49,3%, W10L30 FIXO 52,0%). Fecha a grade em janela 7–10/largura 0,10–0,20 casada com o M9? Decidir junto com a T26, T36, T90–T103 e o pacote §10.
- [ ] **Tese 105 (custo do giro precificado):** custo linear de 0–10 bps sobre |trade| é aliado relativo do λ adaptativo (λ = 1 gira US$ 436.652,88–440.379,18 contra US$ 258.101–304.073; captura líquida do W10L10 sobe de 64,9%/47,8%/41,0% para 68,8%/52,8%/44,7% a 10 bps) e não muda o ranking da T104; em termos absolutos todo NAV cai. Custo linear sai das objeções e o custo fixo por trade entra na grade do M9/M4? Decidir junto com a T26, T36, T90–T104 e o pacote §10.
- [ ] **Tese 106 (custo fixo por chamada):** fixo diário é imposto neutro (90 chamadas para toda política diária; captura do W10L10 69,8% → 70,5% GEOM de F = 0 a F = 10) e não inverte o sinal contra o λ adaptativo; banda de 3% do NAV corta o W10L10 para 38 chamadas/trimestre sem custar NAV mediano já a F = 0, e a F = 50 até o L1B3 passa o W10L10 diário. Banda ~3% entra no desenho e o F real é cotado no M4? Decidir junto com a T26, T36, T90–T105 e o pacote §10.
- [ ] **Tese 107 (custo combinado, oráculo com banda):** fixo e linear somam sem interação (mediana −US$ 2,17 a −US$ 10,52 a F = 50, c = 10 bps) e, com o oráculo na mesma banda de 3%, a captura do W10L10B3 fica <100% em toda a grade (94,5%/79,9%/76,8% no extremo), com arrasto cortado a menos da metade do L1 diário. Sequência de custos T105–T107 fecha com F/c cotados no M4? Decidir junto com a T26, T36, T90–T106 e o pacote §10.
- [ ] **Tese 108 (banda sobre o desvio de delta):** a banda-trade de 3% sobrevive — a banda-delta de 3% chama 63× contra 38×/trimestre, carrega desvio médio de 2,92–2,99% contra 3,95–4,00% e perde NAV com custo (arrasto US$ 3.315,39–3.363,27 contra US$ 2.038,16–2.097,66 a F = 50, c = 10 bps); BD6 iguala chamadas sem ganhar e BD12 (20 chamadas, desvio médio 5,65–5,67%) vence em NAV com F alto. Mantém BT3 com largura casada ao F do M4, aceitando o desvio médio correspondente? Teto de desvio na promessa exige keeper intradia — entra no M4? Decidir junto com a T26, T36, T90–T107 e o pacote §10.
- [ ] **Tese 109 (gas correlacionado):** mesmo F médio alocado aos dias voláteis (LIN F ∝ |r|, QUAD F ∝ r²) cobra da banda — F médio/chamada de 1,34–1,51×F̄ na BT3 e até 1,94–1,98×F̄ na BD12/QUAD contra 0,98–1,00×F̄ no diário; arrasto da BT3 a F̄ = 50, c = 10 bps sobe ~US$ 640 (LIN) a ~US$ 920 (QUAD), de ~42% para ~56%/~63% do arrasto do L1, sem inverter o ranking da T108. M4 cota o F condicional aos dias de chamada e o keeper pode esperar o gas cair? Decidir junto com a T26, T36, T90–T108 e o pacote §10.
- [ ] **Tese 110 (espera pelo gas):** keeper paciente de 1 dia (adia se F_t > 1,5×F̄, teto de desvio 20% do NAV) apaga o prêmio da T109 (F médio/chamada BT3 1,34–1,51×F̄ → 0,89–1,01×F̄, chamadas 38–39 → 31–32, desvio ~4,0% → ~5,2%) e paga a F̄ = 50 (BT3E1 +US$ 323,07–940,72 de NAV mediano a c = 10 bps), mas perde a F̄ = 10 em todas as células; equilíbrio interpolado F̄ ≈ US$ 14–32 nesta escala, segundo dia nunca paga. Espera entra no desenho condicionada ao F do M4? Decidir junto com a T26, T36, T90–T109 e o pacote §10.
- [ ] **Tese 111 (limiar e teto da espera):** grade limiar {1,0; 1,25; 1,5; 2,0; 3,0}×F̄ × teto {10%; 20%; 30%} do NAV — a F̄ = 50 a melhor célula é limiar 1,0× nas seis combinações modo × forma (1,0×/20% ganha US$ 494,86–811,58 da BT3; o par 1,5×/20% da T110 ganha só US$ 115,26–241,64 sob LIN); teto de 10% desliga a espera e nenhum par resgata F̄ = 10 (3 de 90 células positivas, nenhuma > US$ 100). Platô limiar 1,0–1,25×/teto 20% vira o desenho candidato, condicionado ao F do M4? Decidir junto com a T26, T36, T90–T110 e o pacote §10.
- [ ] **Tese 112 (limiar abaixo de 1,0×):** grade limiar {0; 0,5; 0,75; 1,0; 1,25}×F̄ × teto {20%; 30%; 40%} do NAV — a F̄ = 50 a melhor célula é limiar 0 (adiar sempre) em quatro das seis combinações modo × forma (0/30% ganha US$ 705,46–1.388,96 da BT3), mas pagando 0,94–1,22×F̄ por chamada e chamando 19–20× contra 38–39×: é cadência de reset, não timing de gas, com desvio médio de 6,1–6,6% e fração de vitória menor; a F̄ = 10, zero de 90 células vence a BT3. Comparar limiar 0/teto 30% contra banda larga sem espera com chamadas casadas antes de adotar o keeper paciente? Decidir junto com a T26, T36, T90–T111 e o pacote §10.
- [ ] **Tese 113 (banda larga casada):** com chamadas casadas, BT6 (21×) empata com o limiar 0/teto 30% (20×) a F̄ = 50 (3 de 6 combinações, −US$ 463,37 a +US$ 455,78), com desvio médio menor (5,8–6,0% contra 6,4–6,6%), fração de vitória maior e sem cotação de gas em tempo real; BT9 (14×) ganha em 5 de 6; BD12 (20×) e CAD2 perdem; a F̄ = 10 a banda larga ganha da BT3 nas 6 combinações e a espera perde nas 6. Largura de banda vira o eixo principal (BT6–BT9) e a espera, refinamento opcional? Decidir junto com a T26, T36, T90–T112 e o pacote §10.
- [ ] **Tese 114 (largura extrema e espera):** NAV bruto e líquido a F̄ = 10 têm pico interior em BT9–BT12, mas a F̄ = 50 o líquido sobe até a BT18 (6 chamadas, +US$ 1.853,50 a +US$ 2.586,36 sobre a BT3) — quem limita a largura é a promessa: desvio máximo carregado mediano de 16,0–16,4% do NAV na BT3, 30,5–31,3% na BT9 e 34,4–35,4% na BT18 (p90 até 64,3%). Espera sobre banda larga perde nas 30 células a F̄ = 10 e vence só 5 das 18 a F̄ = 50 (limiar 1,0×). Candidato BT6–BT9 casado ao F do M4, espera fora do desenho e teto de largura definido pelo desvio que a promessa tolera? Decidir junto com a T26, T36, T90–T113 e o pacote §10.
- [ ] **Tese 115 (banda larga com teto de desvio):** BT6/BT9/BT12 com teto de desvio pré-chamada de 15–30% do NAV como gatilho OR — o desvio máximo mediano da BT9 cai de 30,6–31,0% para 19,9% com teto de 20% (16–17 chamadas contra 14), custando US$ 84,33–252,20 de NAV mediano a F̄ = 10 e US$ 214,34–521,16 a F̄ = 50; a F̄ = 50, BT12D20 (13 chamadas, 19,9%) domina a BT6 (21 chamadas, 23,2%) nos três eixos nas 6 células; teto ≥ banda/0,25 nunca morde. Candidato vira par (banda, teto) casado ao F do M4 e ao desvio prometido? Decidir junto com a T26, T36, T90–T114 e o pacote §10.
- [ ] **Tese 116 (reset total no gatilho de teto):** pares da T115 com λ = 1 só no teto — p90 do desvio máximo cai para logo abaixo do teto nominal em todos os pares (D20 27,3–28,1% → 19,8% do NAV), mediana mal se move no D20/D25, chamadas caem 1–3, giro sobe US$ 12,6–38,0 mil/90 dias, NAV mediano ambíguo (−US$ 859,43 a +US$ 370,67) e fração vencendo o L1 sobe nas 72 células; BT12D20R perde da BT6 a F̄ = 10 nas 6 células. Candidato vira (banda, teto, reset?) conforme a promessa ser p90 ou mediana. Decidir com a T26, T36, T90–T115 e o pacote §10.
- [ ] **Tese 117 (reset parcial reforçado no teto):** pisos de λ {0,50; 0,75; 0,90} no teto nos pares BT9D15/BT9D20/BT12D20 — o piso 0,50 já entrega o p90 do teto (D20 26,2–28,1% → 19,9% do NAV, reset 19,8%) com US$ 16,5–29,5 mil a menos de giro que o reset total; Q75 empata com o reset em fração vencendo o L1 (36/36 células por piso contra o parcial); NAV mediano ambíguo. Terceiro eixo vira dose (banda, teto, piso). Decidir com a T26, T36, T90–T116 e o pacote §10.
- [ ] **Tese 118 (piso baixo e adaptativo no teto):** Q25 é exatamente o parcial (mínimo da rampa já é 0,25; zero nas 36 células) e Q35 não entrega o p90 (D20 21,9–22,9% do NAV contra 19,9% do Q50); o adaptativo A75 (resíduo-alvo 75% do teto) entrega o mesmo p90 do Q50 com US$ 2,3–4,4 mil a menos de giro e ~1 ponto a menos de fração vencendo o L1, e o A50 supera o Q50 nessa fração em 34/36 células pagando US$ 0,2–3,4 mil de giro; NAV mediano ambíguo. Dose fixa ou proporcional ao evento? Decidir com a T26, T36, T90–T117 e o pacote §10.
- [ ] **Tese 119 (resíduo adaptativo fino no teto):** A85/A90 ainda entregam o p90 do teto (D15 14,9%, D20 19,9% do NAV, igual ao Q50) com US$ 0,7–3,3 mil a menos de giro que o A75, ao custo de 0–1 chamada a mais e ~1 ponto de fração vencendo o L1; A100 vaza o teto no p90 (D20 20,1–20,5%) porque o F do dia empurra o resíduo acima dele; A60 supera o A75 em fração vencendo em 35/36 células pagando giro; NAV mediano ambíguo. Qual resíduo-alvo? Decidir com a T26, T36, T90–T118 e o pacote §10.
- [ ] **Tese 120 (reforço também na banda):** Q50B é quase redundante (fração vencendo o L1 e giro mediano idênticos ao Q50 nas 36 células; piso q na banda só morde fora do teto se banda/q < teto); Q75B/Q90B compram fração vencendo nas 36 células contra o A75 e desvio médio menor pagando US$ 8,2–25,6 mil de giro, NAV mediano ambíguo e p90 do teto imóvel. A promessa é p90 ou também confiabilidade? Decidir com a T26, T36, T90–T119 e o pacote §10.
- [ ] **Tese 121 (largura da banda com reforço):** p90 do teto imóvel (19,8–19,9% do NAV) nas larguras BT6–BT18 com reforço só-teto; largura troca chamadas/giro por desvio médio e o ranking de NAV mediano inverte com o F̄ (BT15 ganha a F̄ = 50, perde a F̄ = 10; BT6 o inverso); Q75B vence o A75 em fração vencendo nas 48 células mas não resgata a confiabilidade da banda larga. Qual largura, dado o F real do keeper (M4)? Decidir com a T26, T36, T90–T120 e o pacote §10.
- [ ] **Tese 122 (teto nas larguras extremas):** p90 segue o teto (D15 14,9–15,0% do NAV, D25 23,7–24,8% com A75); teto apertado não resgata a banda larga (BT15D15A75 perde da âncora em NAV mediano em 11/12 células e em fração vencendo em todas); teto folgado largo só ganha NAV a F̄ = 50 pagando promessa. Qual promessa p90 declarada e qual par (banda, teto), dado o F real do keeper (M4)? Decidir com a T26, T36, T90–T121 e o pacote §10.
- [ ] **Tese 123 (resíduo adaptativo na banda):** A75B empata com Q75B no BT9 (NAV −US$ 132 a +US$ 121, giro US$ 0,4–1,6 mil menor, fração vencendo ligeiramente pior); A50B compra confiabilidade e perde NAV nas 12 células; BT15D20A100B é exatamente o A75. Promessa declarada é resíduo ≤ 6,75% do NAV ou piso de λ? Alvo fração da banda ou absoluto? Decidir com a T26, T36, T90–T122 e o pacote §10.
- [ ] **Tese 124 (alvo absoluto de resíduo):** identidades exatas BT6D20U45 = A75B e BT9D20U675 = A75B; no BT15 o U675 resgata a dose (fração vencendo ganha 11/12 contra o A75B) mas não a banda (perde da âncora nas 12 — frequência de gatilho manda); no BT6 o U675 barateia a superdose (NAV ganha 11/12, giro US$ 2,1–3,0 mil menor). Promessa em % do NAV ou piso de λ? Qual largura, dado o F real (M4)? Decidir com a T26, T36, T90–T123 e o pacote §10.
- [ ] **Tese 125 (alvo absoluto só no teto):** UT675 = U675 exato no BT15 e a ≤US$ 16,20 de NAV no BT9 — a dose só importa no teto; escalonado U90T45 colapsa no UT45 (exato BT9/BT15); UT45 ganha fração vencendo do U675 em 10–11/12 por largura pagando US$ 1,1–3,8 mil de giro. Alvo no teto 4,5% ou 6,75%? Qual largura, dado o F real (M4)? Decidir com a T26, T36, T90–T124 e o pacote §10.
- [ ] **Tese 126 (teto ≠ 20% com alvo absoluto):** o teto manda no p90 do desvio máximo (D15 14,9%, D20 19,8%, D25 24,6–24,7% do NAV) e a dose manda na confiabilidade (UT675 ganha fração vencendo do A75 em 10–12/12 por par); BT9D15 ganha fração e perde NAV nas 12 células contra a âncora, BT9D25 perde fração nas 12 e nem UT45 resgata. Promessa declara p90 de 15%, 20% ou 25%? Decidir com a T26, T36, T90–T125 e o pacote §10.
- [ ] **Tese 127 (custo proporcional c):** nenhum ranking de teto/dose inverte entre 5 e 40 bps (D15 ganha fração e perde NAV, D25 perde fração mesmo com UT45, p90 imóvel em c); c só move banda × L1 diário (vantagem mediana da âncora US$ 2.630 → US$ 3.474). Cotação de c (M4) sai dos pré-requisitos de teto/dose e fica só na viabilidade? Reabrir se c > 40 bps ou superlinear? Decidir com a T26, T36, T90–T126 e o pacote §10.
- [ ] **Tese 128 (impacto superlinear):** teto não inverte e o apertado melhora com γ (D15 fração 11/12 → 12/12, D25 perde fração 12/12 em todo γ, p90 imóvel), mas a dose forte erode (UT45 fração 8/12 → 2/12 e NAV 5/12 → 0/12 de γ = 0 a 0,08; A75 empata 6/12). Dose condicional à curva de impacto cotada (M4) e/ou fracionar a chamada (TWAP)? Decidir com a T26, T36, T90–T127 e o pacote §10.
- [ ] **Tese 129 (fracionamento/TWAP):** fatiar resgata a dose forte na razão γ/n (γ = 0,08: UT45 fração 1/12 a n = 1 → 10/12 a n = 8), equilíbrio s* alto na banda (âncora n = 4: US$ 36,06/fatia extra) e baixo no diário (L1: US$ 8,40); teto imóvel. UT45 com TWAP n ≥ 4 se a ordem extra custar menos que s* (M4), aceitando hedge parcial durante a execução? Decidir com a T26, T36, T90–T128 e o pacote §10.
- [ ] **Tese 130 (impacto permanente vs. temporário):** a economia de fatiar e o s* escalam com (1−p) (âncora n = 4: s* US$ 38,26 a p = 0 → US$ 19,41 a p = 0,5 → 0 a p = 1) e o resgate do UT45 da T129 não replica com semente nova mesmo a p = 0 (fração 4/12 a n = 4, 6/12 a n = 8). Cotar p na venue (M4) e rebaixar UT45 até evidência fora do ruído, com TWAP como economia do UT675? Decidir com a T26, T36, T90–T129 e o pacote §10.
- [ ] **Tese 131 (impacto raiz-quadrada/Almgren):** casada a trade de 10% do NAV, a raiz barateia a banda (trade típico ~13,3% do NAV; vantagem mediana sobre o L1 US$ 4.467 contra US$ 3.979 a γ-eq = 0,08, n = 1) mas fatiar paga ~metade do s* quadrático (âncora n = 4: US$ 20,13 contra US$ 38,12, antes do (1−p) da T130); UT45 sem separação robusta e teto imóvel. Cotar a curva inteira na venue (M4) antes de fixar orçamento de TWAP/dose? Decidir com a T26, T36, T90–T130 e o pacote §10.
- [ ] **Tese 132 (ponto de casamento do impacto raiz):** a vantagem mediana da âncora sobre o L1 cresce com m (US$ 3.765 quadrática → US$ 3.860 R05 → US$ 4.237 R10 → US$ 4.785 R20, n = 1) e o s* de TWAP escala com √m abaixo do quadrático (âncora n = 4: US$ 12,86/18,61/26,02 contra US$ 35,03, antes do (1−p) da T130); UT45 sem separação e teto imóvel. Fecha a ressalva do casamento da T131 e cota a curva inteira na venue (M4)? Decidir com a T26, T36, T90–T131 e o pacote §10.
- [ ] **Tese 133 (expoente do impacto entre 3/2 e 2):** a vantagem mediana da âncora sobre o L1 estreita com α (US$ 4.574 A150 → US$ 4.262 A175 → US$ 4.135 A200, n = 1) mas segue larga, e o s* de TWAP sobe com α (âncora n = 4: US$ 19,62/30,04/39,82, antes do (1−p) da T130); UT45 abaixo da âncora nos três α e teto imóvel. Fecha a ressalva do expoente da T132 e cota a curva inteira na venue (M4)? Decidir com a T26, T36, T90–T132 e o pacote §10.
- [ ] **Tese 134 (impacto permanente sob α < 2):** o desconto (1−p) compõe com α (s* da âncora a n = 4: US$ 19,86 → 10,71 A150 e US$ 30,67 → 16,51 A175 a p = 0,5, zero a p = 1; razão por célula com mediana 0,53–0,54); UT45 abaixo da âncora em todo p e teto imóvel. Fecha a ressalva p × α da T133 e cota a curva inteira na venue (M4)? Decidir com a T26, T36, T90–T133 e o pacote §10.
- [ ] **Tese 135 (p fino sob α < 2):** sem curvatura — a razão s*(p)/s*(0) segue (1−p) nos quartos (âncora n = 4: 0,72/0,49/0,25 A150 e 0,72/0,47/0,24 A175 contra 0,75/0,50/0,25 previstos); UT45 sem separação (mediana −US$ 77 a +US$ 5; T134 achou −247 a −171 — ruído entre sementes) e teto imóvel. Fecha a ressalva do p fino da T134 e cota a curva inteira na venue (M4)? Decidir com a T26, T36, T90–T134 e o pacote §10.
- [ ] **Tese 136 (ponto de casamento m sob α < 2):** a razão s*(m)/s*(10%) segue (m/0,10)^(2−α) nos dois α (âncora n = 4, p = 0: 0,68/1,44 A150 e 0,81/1,22 A175 contra 0,71/1,41 e 0,84/1,19 previstos) e a vantagem da âncora cresce com m (US$ 4.072 → 4.929 A150); UT45 sem separação (mediana −US$ 87 a +US$ 102 — sinal trocado entre sementes) e teto imóvel. Fecha a ressalva do casamento da T135 e cota a curva inteira na venue (M4)? Decidir com a T26, T36, T90–T135 e o pacote §10.
- [ ] **Tese 137 (nível γ-eq sob α < 2):** a razão s*(γ)/s*(0,08) segue γ/0,08 nos dois α, levemente superlinear (âncora n = 4, p = 0: 0,53/2,18 A150 e 0,51/2,13 A175 contra 0,50/2,00 previstos) e a vantagem da âncora cresce com γ (US$ 3.663 → 5.463 A150); UT45 negativo nas 18 combinações nesta semente (mediana −US$ 245 a −49 — sinal trocado entre sementes) e teto imóvel. Fecha a ressalva do nível γ da T136 e cota a curva inteira na venue (M4)? Decidir com a T26, T36, T90–T136 e o pacote §10.
- [ ] **Tese 138 (n = 8 fatias sob α < 2):** a segunda dobra vale ~1/5 da primeira — s* marginal de 4→8 com mediana de US$ 4,32/4,71 a p = 0 (A150/A175, 23%/17% do s* médio de 1→4) e ~US$ 2,3 a p = 0,5, e a vantagem da âncora segue acima de ~US$ 3,1 mil em todo n; UT45 sem separação (mediana −US$ 11 a +41 — sinal trocado entre sementes) e teto imóvel. Fecha a ressalva do n = 8 da T137 e cota a curva inteira e o custo s por ordem extra na venue (M4)? Decidir com a T26, T36, T90–T137 e o pacote §10.
- [ ] **Tese 139 (n = 16 fatias sob α < 2):** a terceira dobra vale ~1/3 da segunda — s* marginal de 8→16 com mediana de US$ 1,52/1,31 a p = 0 (A150/A175, 34%/26% do marginal de 4→8) e ~US$ 0,7 a p = 0,5, e a vantagem da âncora segue acima de ~US$ 3,0 mil em todo n; UT45 sem separação robusta (mediana −US$ 38 a +83 — sinal oscilando entre sementes) e teto imóvel. Fecha a ressalva do n = 16 da T138 e cota a curva inteira e o custo s por ordem extra na venue (M4)? Decidir com a T26, T36, T90–T138 e o pacote §10.
- [ ] **Tese 140 (γ fino sob α < 2):** a escala s*(γ) interpola nos pontos finos — razão s*(γ)/s*(0,08) com mediana 0,28/0,52/1,54 (A150) e 0,27/0,54/1,54 (A175) contra 0,25/0,50/1,50 previstos, o mesmo leve excesso superlinear da T137, e a vantagem da âncora segue acima de ~US$ 3,1 mil mesmo a γ = 0,02; UT45 sem separação (mediana −US$ 121 a +20, gradiente em γ — sinal oscilando entre sementes) e teto imóvel. Fecha a ressalva do γ fino da T139 e cota a curva inteira e o custo s por ordem extra na venue (M4)? Decidir com a T26, T36, T90–T139 e o pacote §10.
- [ ] **Tese 141 (n = 32 fatias sob α < 2):** a quarta dobra vale ~1/3 da terceira por ordem extra — e em dólares, quase nada: s* marginal de 16→32 com mediana de US$ 0,52/0,41 a p = 0 (A150/A175) e US$ 0,27/0,21 a p = 0,5, s* médio a n = 32 de só US$ 3,08/3,81 a p = 0, e a vantagem da âncora segue acima de ~US$ 3,1 mil em todo n; UT45 positivo nesta semente, mas pequeno (mediana +US$ 13 a +78 — sinal oscilando entre sementes) e teto imóvel. Fecha a ressalva do n = 32 da T140 e cota a curva inteira e o custo s por ordem extra na venue (M4)? Decidir com a T26, T36, T90–T140 e o pacote §10.
- [ ] **Tese 142 (interação m × γ sob α < 2):** a multiplicatividade se confirma nos cantos — razão s*(m,γ)/s*(base) da âncora a p = 0 de 0,35/1,39/0,69/2,76 (A150) e 0,44/1,65/0,56/2,37 (A175) contra 0,35/1,41/0,71/2,83 e 0,42/1,68/0,59/2,38 previstos pelo produto das escalas separadas, sem termo de interação detectável, e a vantagem da âncora segue acima de ~US$ 3,0 mil em todos os cantos; UT45 negativo nesta semente (mediana −US$ 341 a −7 — sinal oscilando entre sementes) e teto imóvel. Fecha a ressalva da interação m × γ da T141 e cota a curva inteira e o custo s por ordem extra na venue (M4)? Decidir com a T26, T36, T90–T141 e o pacote §10.
- [ ] **Tese 143 (p fino sob γ ≠ 0,08, interação p × γ):** o desconto (1−p) não depende de γ — razão s*(p)/s*(0) da âncora com mediana de 0,74–0,76 / 0,48–0,52 / 0,24–0,28 para p = 0,25/0,5/0,75 contra 0,75/0,50/0,25 previstos nos três γ (0,04/0,08/0,16) e nos dois α, sem gradiente em γ, e a vantagem da âncora segue acima de ~US$ 3,5 mil em toda combinação; UT45 negativo nesta semente (mediana −US$ 167 a −8 — sinal oscilando entre sementes) e teto imóvel. Fecha a ressalva do p fino sob γ ≠ 0,08 da T142 e cota a curva inteira e o custo s por ordem extra na venue (M4)? Decidir com a T26, T36, T90–T142 e o pacote §10.
- [ ] **Tese 144 (n = 64 fatias sob α < 2):** a quinta dobra vale ~1/3 da quarta por ordem extra e só centavos — s* marginal de 32→64 com mediana de US$ 0,17/0,14 a p = 0 (A150/A175) e US$ 0,11/0,06 a p = 0,5, s* médio a n = 64 de US$ 1,55/1,95, vantagem da âncora acima de ~US$ 3,0 mil em todo n; UT45 sem separação nesta semente (mediana −US$ 57 a +35 — sinal oscilando entre sementes) e teto imóvel. Fecha a ressalva do n = 64 da T143, decide n ∈ {4; 8; 16} pelo s cotado contra o marginal de cada dobra e cota a curva inteira e o custo s por ordem extra na venue (M4)? Decidir com a T26, T36, T90–T143 e o pacote §10.
- [ ] **Tese 145 (γ abaixo de 0,02 sob α < 2):** a escala em γ extrapola abaixo de 0,02 — razão s*(γ)/s*(0,08) da âncora de 0,071/0,065 a γ = 0,005 (A150/A175, previsto 0,0625) e 0,132/0,128 a γ = 0,01 (previsto 0,125), s* a p = 0 de US$ 1,22/1,75 a γ = 0,005, vantagem da âncora acima de ~US$ 2,7 mil em toda combinação; UT45 sem separação nesta semente (mediana −US$ 147 a +51 — sinal oscilando entre sementes) e teto imóvel. Fecha a ressalva do γ abaixo de 0,02 da T144 e cota a curva inteira e o custo s por ordem extra na venue (M4)? Decidir com a T26, T36, T90–T144 e o pacote §10.
- [ ] **Tese 146 (p fino sob m ≠ 10%, interação p × m):** o desconto (1−p) não depende de m — razão s*(p)/s*(0) da âncora com mediana de 0,742–0,771 / 0,489–0,514 / 0,229–0,270 para p = 0,25/0,5/0,75 contra 0,75/0,50/0,25 previstos nos três m (5%/10%/20%) e nos dois α, sem gradiente em m, e a vantagem da âncora segue acima de ~US$ 3,6 mil em toda combinação; UT45 negativo nesta semente (mediana −US$ 176 a −39 — sinal oscilando entre sementes) e teto imóvel. Fecha a ressalva do p fino sob m ≠ 10% da T145 e cota a curva inteira e o custo s por ordem extra na venue (M4)? Decidir com a T26, T36, T90–T145 e o pacote §10.
- [ ] **Tese 147 (γ muito baixo, abaixo de 0,005, sob α < 2):** a escala em γ extrapola duas ordens abaixo da base e o s* vira centavos — s* mediano da âncora a p = 0 de US$ 0,20/0,38 a γ = 0,001/0,002 (A150), economia total de fatiar a γ = 0,001 de só US$ 8,80/12,86 em 90 dias, e a vantagem da âncora segue acima de ~US$ 3,0 mil em toda combinação; UT45 negativo nesta semente (mediana −US$ 329 a −20 — sinal oscilando entre sementes) e teto imóvel. Fecha a ressalva do γ abaixo de 0,005 da T146 e cota a curva inteira e o custo s por ordem extra na venue (M4)? Decidir com a T26, T36, T90–T146 e o pacote §10.
- [ ] **Tese 148 (m fino 7,5%/15% sob γ ≠ 0,08, α < 2):** a escala interior se confirma nos dois γ — razão s*(m)/s*(10%) da âncora de 0,853/0,828 a m = 7,5% e 1,237/1,246 a m = 15% (A150) contra 0,866/1,225 previstos, sem gradiente em γ, e a vantagem da âncora segue acima de ~US$ 3,2 mil em toda combinação; UT45 sem separação (mediana −US$ 179 a +US$ 69 — sinal oscilando entre sementes) e teto imóvel. Fecha a ressalva do m fino sob γ ≠ 0,08 da T147 e cota a curva inteira e o custo s por ordem extra na venue (M4)? Decidir com a T26, T36, T90–T147 e o pacote §10.
- [ ] **Tese 149 (γ = 0 exato, α < 2):** invariância exata a α/p/n e s* = 0 nas 336 células BE — fatiar só paga se houver impacto; a banda vence o L1 mesmo sem impacto (US$ 1.283–4.956); UT45 sem separação (mediana −US$ 318 a +US$ 235 — sinal oscilando entre sementes) e teto imóvel. Fecha a ressalva do γ = 0 da T148 e cota o impacto antes do custo s por ordem extra na venue (M4)? Decidir com a T26, T36, T90–T148 e o pacote §10.
- [ ] **Tese 150 (n = 128 fatias, α < 2):** sexta dobra vale ~1/3 da quinta e só centavos (s* marginal 64→128 US$ 0,06/0,04 a p = 0, razão 0,35/0,30; s* médio a n = 128 US$ 0,81/0,98); vantagem da âncora acima de ~US$ 3,2 mil em todo n; UT45 sem separação na âncora (mediana −US$ 152 a −US$ 12 — sinal oscilando entre sementes) e teto imóvel. Fecha a ressalva do n = 128 da T149 e decide n ∈ {4; 8; 16} pelo s cotado (M4)? Decidir com a T26, T36, T90–T149 e o pacote §10.
- [ ] **Tese 151 (rebate maker, c < 0, α < 2):** rebate paga quem gira mais (ganho de NAV de c = +10 para −5 bps: US$ 611 mediano no L1 contra US$ 247 na âncora), mas a vantagem da âncora cai só de US$ 3.918 para US$ 3.526 (mínimo US$ 1.664 a c = −5); rebate de equilíbrio implícito de −115 a −224 bps, UT45 sem separação em nenhum c, s* invariante a c e teto imóvel. Fecha a ressalva do rebate aberta desde a T127 e trata c como orçamento da cotação (M4)? Decidir com a T26, T36, T90–T150 e o pacote §10.
- [ ] **Tese 152 (c taker alto 25/50 bps, α < 2):** c alto alarga a vantagem da âncora de US$ 3.830 (c = 10) a US$ 4.907 (c = 50), inclinação ~US$ 25/bp sem curvatura; perda de NAV da âncora de US$ 639 (~US$ 16/bp) contra US$ 1.601 do L1; UT45 sem separação, s* invariante a c e teto imóvel. Fecha os dois lados de c com a T151 e trata venue cara como negociação de c (M4), não redesenho da banda? Decidir com a T26, T36, T90–T151 e o pacote §10.
- [ ] **Tese 153 (c correlacionado com |r|, α < 2):** à mesma média de 10 bps, spread em estresse alarga a vantagem da âncora de US$ 3.957 (fixo) a US$ 4.113 (LIN) e US$ 4.239 (QUAD), ganho pareado QUAD positivo nas 72 células; perda de NAV da âncora de US$ 128/235 contra US$ 247/445 do L1 (c efetivo ~17/23 bps); UT45 sem separação, s* quase invariante e teto imóvel. Fecha c em nível, inclinação e forma com T151+T152 e trata estresse como cotação de c efetivo (M4)? Decidir com a T26, T36, T90–T152 e o pacote §10.
- [ ] **Tese 154 (c em estresse w = 0,5, α < 2):** no meio do caminho a vantagem já alarga de US$ 3.864 (fixo) a US$ 3.936 (LIN) e US$ 3.904 (QUAD), ganho pareado +US$ 44/+64; perda de NAV da âncora de US$ 64/123 (metade da de w = 1, c efetivo ~14/17 bps); UT45 sem separação, s* quase invariante e teto imóvel. Fecha c em nível, inclinação, forma e peso com T151+T152+T153 e trata w como parâmetro da cotação de c efetivo (M4)? Decidir com a T26, T36, T90–T153 e o pacote §10.
- [ ] **Tese 155 (curva em w do c em estresse na mesma semente, α < 2):** ganho pareado +US$ 51/+84 (LIN w = 0,5/1) e +US$ 63/+112 (QUAD), razão 0,61/0,56 — quase linear, o ~1/3 cruzando sementes era ruído; perda de NAV da âncora US$ 58/144 (LIN) e US$ 136/288 (QUAD), c efetivo ~13/18 e ~18/26 bps; UT45 negativo nos cinco c, s* quase invariante e teto imóvel. Fecha c em nível, inclinação, forma, peso e curva com T151–T154 e trata w como parâmetro da cotação de c efetivo (M4)? Decidir com a T26, T36, T90–T154 e o pacote §10.
- [ ] **Tese 156 (w nos quartos do c em estresse na mesma semente, α < 2):** ganho pareado +US$ 21/+45/+66/+93 (LIN w = 0,25/0,5/0,75/1) e +US$ 38/+78/+126/+158 (QUAD), razões 0,23/0,48/0,71 e 0,24/0,49/0,80 — reta ponto a ponto, sem curvatura entre os pontos da T155; perda de NAV da âncora US$ 36/73/111/138 (LIN) e US$ 72/127/187/258 (QUAD), c efetivo ~12/14/16/18 e ~14/17/20/24 bps; UT45 negativo nos nove c, s* quase invariante e teto imóvel. Fecha c também nos quartos com T151–T155 e trata w como parâmetro da cotação de c efetivo (M4)? Decidir com a T26, T36, T90–T155 e o pacote §10.



## O que este material não conseguiu verificar

- **Custo da assincronia (Tese 4):** nenhum cenário modela execução assíncrona; keeper fee, slippage real e latência do keeper do GMX não têm número no repo. Front-running/MEV ganhou quantificação ilustrativa na Tese 31 (cenário 44) — grades `i = f = 1%` sem fonte; a extração real continua sem base até o M4.
- **Efeito simulado da Tese 7:** nenhum cenário simula a redução do short para 1,5x. A seção da Tese 7 usa aritmética da fórmula documentada, marcada como tal — não é resultado de simulação. Um cenário que meça a desalavancagem seria cenário novo e estava fora do escopo desta tarefa.
- **Margem de manutenção real da venue:** o limite de +50% é otimista e documentado como tal; o valor real (e o buffer da Tese 7) depende de medição na venue escolhida, ainda não feita.
- **Taxas atuais das venues:** as taxas da Hyperliquid foram reconferidas em 2026-12-10 (tier 0 de perps: taker 0,045% / maker 0,015%, inalteradas — fontes atualizadas em dez/2026, incl. memeburn 2026-12-08 e onfinality); as do GMX foram reconferidas em 2026-12-09 (C3 da revisão adversarial) e ao vivo em 2026-12-10 — 0,05–0,07% por lado, já refletidas na tabela da Tese 1 vs 2 e no `RELATORIO_VIABILIDADE.md` (§§ 4.1, 6 e 7). M2 (baseline de funding defasado) passa a constar no parágrafo "O que o funding cobre" acima e nas Teses 5 e 9 do relatório, com a taxa de 2026 re-derivada (nota de 2026-12-10 19:36). Reconferir ambas na implantação, pois podem ter mudado desde então.
- **Cenários 25–26:** incorporados no Adendo (2026-12-09 23:36) — despeg do USDC (−13% no NAV, cenário 25) e swap de resgate (haircut de 0,0744 BTC, cenário 26). Ver a seção "Adendo — cenários 25–26".
- **Tese 15 (puts):** integrada 2026-12-11 — números verificados rodando `sim_t15_puts.py` (todos batem com `results_t15_puts.csv`), cenário 27 na simulação principal cruza os mesmos números, seção própria acima. Ressalva mantida: nada da T15 tocou uma série real de preços (M9) e o spread de 50 bps sobre strikes deep ITM é hipótese, não cotação.
- **Tese 16 (DLC):** integrada 2026-12-11 — números verificados rodando `sim_t16_dlc.py` (todos batem com `results_t16_dlc.csv`), cenário 28 na simulação principal cruza os mesmos números, seção própria acima. Ressalvas mantidas: nada da T16 tocou uma série real de preços (M9), o prêmio de 3% APY é parâmetro do precedente SATD (não cotação de mercado), não existe mercado de provedores de DLC hoje, e o spread de fechamento antecipado de 25–100 bps é hipótese, não cotação.
- **Tese 17 (alvo mensal):** integrada 2026-12-11 — números verificados rodando `sim_t17_mensal.py` (todos batem com `results_t17_mensal.csv`), cenário 29 na simulação principal cruza os mesmos números, seção própria acima. Ressalva mantida: caminhos de 30 dias construídos à mão, sem história real (M9) — frequência real de meses de +50% e de disparos da banda não medida.
- **Tese 18 (sinal):** integrada 2026-12-11 — números verificados rodando `sim_t18_sinal.py` (todos batem com `results_t18_sinal.csv`), cenário 30 na simulação principal cruza os mesmos números, seção própria acima. Ressalvas mantidas: caminhos toy e dois anos gaussianos semeados, sem história real (M9), funding zero (M8), execução instantânea a maker sem fallback M4, limiares a priori sem busca em grade.
- **Tese 19 (pareado UP/DOWN):** criada e integrada 2026-12-11 — números verificados rodando `sim_t19_pareado.py` (batem com `results_t19_pareado.csv`), cenário 32 cruza os mesmos números, seção própria acima. Ressalvas mantidas: demanda UP não medida em tamanho nem preço, re-pareamento total assumido na trilha pareada (a tabela pró-cíclica mede a hipótese, não a resolve), caminhos à mão sem história real (M9), funding M8 com inclinação ilustrativa extrapolada nas caudas, saída no meio da época e substância jurídica não modeladas.
- **Tese 20 (futuros datados):** criada e integrada 2026-12-11 — números verificados rodando `sim_t20_futuros.py` (batem com `results_t20_futuros.csv`), cenário 33 cruza os mesmos números, seção própria acima. Ressalvas mantidas: base real não medida (nenhum número é cotação, decaimento linear sem saltos é hipótese), vantagem de taxa é do ajuste de delta e não do futuro (a perp pode ajustar delta também), venue datada líquida centralizada não desenhada, contrato inverso fora do modelo, caminhos à mão sem história real (M9).
- **Tese 21 (vol-target):** criada e integrada 2026-12-11 — números verificados rodando `sim_t21_vol.py` (batem com `results_t21_vol.csv`), cenário 34 cruza os mesmos números, seção própria acima. Ressalvas mantidas: RMS de 4 semanas e alvo de 3,5% a priori sem busca em grade, caminhos à mão sem história real (M9), funding constante (M8 piora o crash de todas as trilhas), trade de mudança de L não precificado além da liquidação cheia, mint/resgate com L variável não desenhado.
- **Tese 22 (rendimento do colateral):** criada e integrada 2026-12-11 — números verificados rodando `sim_t22_yield.py` (batem com `results_t22_yield.csv`), cenário 35 cruza os mesmos números, seção própria acima. Ressalvas mantidas: y=4%/ano é grade ilustrativa sem fonte (nenhum protocolo cotado), fronteira de liquidação otimista sem manutenção/taxas, funding constante (M8), reabertura pós-liquidação sem custo de keeper além da liquidação, fila de resgate da fração ilíquida não modelada, caminhos à mão sem história real (M9).
- **Tese 23 (tranches escalonadas):** criada e integrada 2026-12-11 — números verificados rodando `sim_t23_escalonado.py` (batem com `results_t23_escalonado.csv`), cenário 36 cruza os mesmos números, seção própria acima. Ressalvas mantidas: caminhos a mão sem história real (M9), funding constante (M8), fronteira de liquidação otimista em fechamento diário, mint/resgate diário sobre o agregado não desenhado em contrato (alocação entre tranches, tranche morta), custo fixo de keeper/gás ×7 não precificado.
- **Tese 24 (numerário):** criada e integrada 2026-12-11 — números verificados rodando `sim_t24_numerario.py` (batem com `results_t24_numerario.csv`), cenário 37 cruza os mesmos números, seção própria acima. Ressalvas mantidas: caminhos a mão sem história real (M9), funding constante (M8), fronteira de liquidação otimista, alvo sem custo é teto (gamma não precificado), hedge com maker diário sem fallback (M4) e margem infinita para o delta, caminho de oscilação intra-semana é determinístico construído.
- **Tese 25 (reserva de suavização):** criada e integrada 2026-12-11 — números verificados rodando `sim_t25_reserva.py` (batem com `results_t25_reserva.csv`), cenário 38 cruza os mesmos números, seção própria acima. Ressalvas mantidas: caminhos a mão sem história real (M9), funding constante (M8), fronteira otimista, coorte única sem entrada/saída na tabela (arbítrio só em aritmética), reserva sem rendimento/risco de emissor, parâmetros 30/50 e 50/100 a priori, reabertura pós-liquidação não modelada.
- **Tese 26 (banda de preço):** criada e integrada 2026-12-11 — números verificados rodando `sim_t26_banda.py` (batem com `results_t26_banda.csv`), cenário 39 cruza os mesmos números, seção própria acima. Ressalvas mantidas: caminhos a mão sem história real (M9 — frequência de oscilação acima de cada banda não medida), funding constante (M8), fronteira otimista e checagem só no fechamento diário, bandas 5/10/25% a priori, custo fixo de keeper/gás por disparo não precificado, mint/resgate no meio da época não desenhado.
- **Tese 27 (multi-venue):** criada e integrada 2026-12-11 — números verificados rodando `sim_t27_multivenue.py` (batem com `results_t27_multivenue.csv`), cenário 40 cruza os mesmos números, seção própria acima. Ressalvas mantidas: caminhos a mão sem história real (M9), funding constante e igual nas venues (M8 — diferencial real não medido), fronteira otimista, falha instantânea sem processo de recuperação, p e custo fixo de US$ 5/semana são grades ilustrativas (não estimativas), adapters/reconciliação por venue e mint/resgate com fatia morta não desenhados.
- **Tese 28 (empréstimo com loop):** criada e integrada 2026-12-11 — números verificados rodando `sim_t28_emprestimo.py` (batem com `results_t28_emprestimo.csv`), cenário 41 cruza os mesmos números, seção própria acima. Ressalvas mantidas: caminhos à mão sem história real (M9), `y_b`/`y_s`/`LT`/bônus são grades ilustrativas sem fonte (nenhum pool cotado; LTV real USDC→wBTC e profundidade decidem a escala), fronteira otimista em fechamento semanal sem liquidação parcial/close factor, slippage da reancora além dos 0,03% não modelado, resgate com dívida aberta não desenhado.
- **Tese 29 (funding gate):** criada e integrada 2026-12-11 — números verificados rodando `sim_t29_funding_gate.py` (batem com `results_t29_funding_gate.csv`), cenário 42 cruza os mesmos números, seção própria acima. Ressalvas mantidas: caminhos à mão sem história real (M9 — frequência/duração/correlação dos regimes de funding decidem), grades de regime ilustrativas sem fonte, média de 4 semanas e limiares 0/−10% a priori, ligar/desligar fora do modelo com slippage/fallback M4 não modelados, mint/resgate com token desligado não desenhado, troca de venue da Tese 5 não modelada como alternativa.
- **Tese 30 (swing pricing):** criada e integrada 2026-12-11 — números verificados rodando `sim_t30_swing.py` (batem com `results_t30_swing.csv`), cenário 43 cruza os mesmos números, seção própria acima. Ressalvas mantidas: `k` é grade ilustrativa sem fonte (impacto real é o M4; em US$ 90 mil nada morde), BTC parado apaga a correlação estresse/preço, estimativa do custo assumida perfeita (erro/governança fora do modelo), fluxo contínuo vs lote não combinado com a T23, substância jurídica de preço de resgate variável não modelada, sem história real de fluxos.
- **Tese 31 (front-running):** criada e integrada 2026-12-11 — números verificados rodando `sim_t31_frontrun.py` (batem com `results_t31_frontrun.csv`), cenário 44 cruza os mesmos números, seção própria acima. Ressalvas mantidas: `i`/`f`/fator do ALEAT/spread do LEILÃO são grades sem fonte (M4 decide), caminhos à mão sem história real (M9 — turnover por regime não medido), funding constante (M8), decaimento de impacto do TWAP assumido, sorteio verificável e fluxo privado na venue não desenhados, fronteira otimista, adversário passivo.
- **Tese 32 (contrato inverso):** criada e integrada 2026-12-11 — números verificados rodando `sim_t32_inverso.py` (batem com `results_t32_inverso.csv`), cenário 45 cruza os mesmos números, seção própria acima. Ressalvas mantidas: nenhuma venue inversa cotada (taxa, funding, `mm`, profundidade são grades/desconhecidos, M4), funding inverso é outro mercado e a igualdade de taxa com o linear é hipótese, perp inverso líquido sobretudo centralizado (custódia, ADL) e escasso on-chain, base índice/oráculo não modelada, funding constante (M8, dobrado no inverso), caminhos à mão sem história real (M9), pacote sem `mm` na tabela (+98,02% com `mm = 1%`), mint/resgate com margem custodial não desenhado.
- **Tese 33 (recapitalização contingente):** criada e integrada 2026-12-11 — números verificados rodando `sim_t33_recap.py` (batem com `results_t33_recap.csv`), cenário 46 cruza os mesmos números, seção própria acima. Ressalvas mantidas: taxa de compromisso/desconto/teto/gatilho são grades sem fonte e nenhum provedor standby foi cotado (mercado inexistente para este vault hoje), injeção instantânea assume escrow e keeper perfeito (gap/latência fora do modelo), margem de manutenção ignorada (fronteiras otimistas), funding constante (M8), caminhos à mão sem história real (M9 — frequência de spikes que revertem decide banda vs recap), mint/resgate na semana do gatilho e substância jurídica do standby não desenhados.
- **Tese 34 (âncora TWAP/clamp):** criada e integrada 2026-12-11 — números verificados rodando `sim_t34_ancora.py` (batem com `results_t34_ancora.csv`), cenário 47 cruza os mesmos números, seção própria acima. Ressalvas mantidas: wicks de ±10%/±30% são grades de estresse sem fonte (feed já mediano, BTC profundo — distribuição real de `e` na hora do lote não medida, M9), janela de 24h/clamp de 2%/wick de 1h a priori sem busca em grade, execução ao preço verdadeiro (basis oráculo/venue fora do modelo), morte só no fechamento semanal (fronteiras otimistas), mint/resgate durante o wick e custo on-chain do TWAP não modelados, funding constante (M8).
- **Tese 35 (liveness do keeper):** criada e integrada 2026-12-12 — números verificados rodando `sim_t35_keeper.py` (batem com `results_t35_keeper.csv`), cenário 48 cruza os mesmos números, seção própria acima. Ressalvas mantidas: probabilidade/duração de falha não estimadas (custo condicional, não risco esperado), recompensa de 0,1% é grade sem fonte e gás/MEV do resgate fora do modelo, caminhos à mão sem história real (M9), morte só no fechamento semanal (fronteiras otimistas), funding constante (M8), mint/resgate durante a falha não modelado, FLAT1 assume fechamento executável justamente quando o keeper faltou.
- **Tese 36 (reâncora assimétrica):** criada e integrada 2026-12-12 — números verificados rodando `sim_t36_assimetrica.py` (batem com `results_t36_assimetrica.csv`), cenário 49 cruza os mesmos números, seção própria acima. Ressalvas mantidas: caminhos à mão sem história real (M9 — frequência tendência vs reversão decide o sinal), funding constante sobre nocional congelado (premia não reancorar no plano), morte só no fechamento semanal (fronteiras otimistas), mint/resgate com `L ≠ 1` não modelado (coortes), limiares +5%/−8% e teto de 4 semanas a priori sem busca em grade.
- **Tese 37 (coortes transitórias):** criada e integrada 2026-12-12 — números verificados rodando `sim_t37_coortes.py` (batem com `results_t37_coortes.csv`), cenário 50 cruza os mesmos números. Ressalvas mantidas: caminhos à mão sem história real (M9 — distribuição de `r1` na entrada e seleção adversa são hipóteses, não medições), aporte único igual ao NAV inicial, funding constante (M8), morte só no fim da época (fronteiras otimistas), custo fixo de US$ 5 e settle extra de 0,03% são grades sem fonte (M4), liquidez do receipt, resgate intra-época e substância jurídica da coorte não modelados.
- **Tese 38 (loop de composabilidade):** criada e integrada 2026-12-12 — números verificados rodando `sim_t38_loop.py` (batem com `results_t38_loop.csv`), cenário 51 cruza os mesmos números. Ressalvas mantidas: nenhum mercado aceitou DOWN como colateral (LTV/`LTV_liq` 85%/taxa 8%/desconto 2% são grades sem fonte, M4), caminhos à mão sem história real (M9 — frequência de semanas acima de cada limiar), liquidação só no limiar monótono semanal (pico intra-semana fora), custo/capacidade do loop e desconto secundário omitidos (crash é teto aritmético), funding constante (M8), efeito sistêmico da venda forçada não modelado.
- **Tese 39 (hedge de carteira):** criada e integrada 2026-12-12 — números verificados rodando `sim_t39_hedge.py` (batem com `results_t39_hedge.csv`), cenário 52 cruza os mesmos números. Ressalvas mantidas: caminhos à mão sem história real (M9 — tendência vs. reversão decide o sinal), funding constante (M8 — negativo no crash corrói o hedge), caixa a 0% (penaliza quem carrega caixa), taxa de ajuste de 0,10% ilustrativa sem desconto secundário nem capacidade do lote (M4), imposto/custódia/motivos de não vender fora do modelo, morte só no fechamento semanal (fronteiras otimistas).
- **Tese 40 (desconto secundário):** criada e integrada 2026-12-12 — números verificados rodando `sim_t40_desconto.py` (batem com `results_t40_desconto.csv`), cenário 53 cruza os mesmos números. Ressalvas mantidas: descontos de 1%/3%/5% e MM de 0,35% são grades sem fonte (nenhum mercado secundário de DOWN existe, M4), caminhos `(r1, r2)` à mão sem frequência de saída forçada (M9 — custo condicional, não médio), funding/settle do resto da semana omitidos no esperar (<~0,14%), arbitrador sem limite de capital nem risco de hedge, premium simétrico não tabelado, morte só no fechamento da época (fronteiras otimistas).
- **Tese 41 (cesta multi-ativo):** criada e integrada 2026-12-12 — números verificados rodando `sim_t41_cesta.py` (batem com `results_t41_cesta.csv`), cenário 54 cruza os mesmos números. Ressalvas mantidas: caminhos `(r_btc, r_eth)` à mão sem história real (M9 — correlação em estresse decide e não foi medida), funding igual nos dois ativos é grade (M8), taxa de ajuste de 0,10% ilustrativa sem desconto/capacidade (M4), morte só no fechamento semanal (fronteiras otimistas), resgate/oráculo de dois sleeves não desenhados, só dois ativos testados.
- **Tese 42 (corrida sob impairment):** criada e integrada 2026-12-12 — números verificados rodando `sim_t42_corrida.py` (batem com `results_t42_corrida.csv`), cenário 55 cruza os mesmos números. Ressalvas mantidas: `h`/`q` são grades à mão sem frequência de impairment de venue (M4/M9 — custo condicional), recuperação como fração fixa sem prazo/custo jurídico, pausa de 1 semana ±10% ilustrativa sem funding/settle, taxa e custo de desmontar fora (T30), holders homogêneos e informados ao mesmo tempo (informação assimétrica piora o FIFO), fundo de seguro não aplicado ao haircut (interação com a T25 não modelada).
- **Tese 43 (capacidade/teto de mint):** criada e integrada 2026-12-12 — números verificados rodando `sim_t43_capacidade.py` (batem com `results_t43_capacidade.csv`), cenário 56 cruza os mesmos números. Ressalvas mantidas: grades `A = 50` bps e `ADV = US$ 2 bi/dia` sem fonte (M4 — nível do breakeven é grade; forma `sqrt(NAV)` e fator `r^1,5` do delta não são), funding não cai com a participação no open interest (segundo canal de capacidade não modelado, M8), ADV constante no estresse, impacto simétrico sem fatiamento/TWAP, `|r| = 10%` típico é grade, caminhos à mão sem história real (M9).
- **Tese 44 (ADL):** criada e integrada 2026-12-12 — números verificados rodando `sim_t44_adl.py` (batem com `results_t44_adl.csv`), cenário 57 cruza os mesmos números. Ressalvas mantidas: `f`/`Pa`/`h` são grades à mão sem fonte (M4 — custo condicional, não probabilidade), ADL repetido após o rehedge fora do modelo, rehedge executa a `Pa` sem slippage/fallback no estresse, preço de fechamento do ADL pode diferir do mark, funding da semana omitido (M8), fila real pode priorizar alavancagem (short 1x com margem cheia pode estar atrás — só o M4 diz), caminhos à mão sem história real (M9).
- **Tese 45 (colateral misto):** criada e integrada 2026-12-12 — números verificados rodando `sim_t45_colateral_misto.py` (batem com `results_t45_colateral_misto.csv`), cenário 58 cruza os mesmos números. Ressalvas mantidas: desconto do wBTC de 10% é grade sem fonte (M4 — nenhum desconto real medido), despeg de 13% é a mínima do cenário 25 e não previsão, correlação entre os dois despegs desconhecida (minimax vale p/ evento isolado), fronteira LIQ=0 é a convenção otimista do repo sem manutenção e margem cross em wBTC a mudaria (T32/M4), funding constante grade (M8), custo de vender (1−α) no mint não modelado, caminhos à mão sem história real (M9).
- **Tese 46 (tranche júnior):** criada e integrada 2026-12-12 — números verificados rodando `sim_t46_tranche_junior.py` (batem com `results_t46_tranche_junior.csv`), cenário 59 cruza os mesmos números. Ressalvas mantidas: prêmios de 10%/50% ao ano sobre `J` são grades sem fonte (M4 — preço justo é o do put spread semanal da T15), caminhos à mão sem história real (M9), funding constante inteiro ao sênior (M8), morte só no fechamento semanal (fronteiras otimistas), mint/resgate com júnior depletado não desenhado (T37), substância jurídica de tranche/seguro não modelada.
- **Tese 47 (basis mark/index):** criada e integrada 2026-12-12 — números verificados rodando `sim_t47_basis_mark.py` (batem com `results_t47_basis_mark.csv`), cenário 60 cruza os mesmos números. Ressalvas mantidas: beta ±10% e alargamento de 2pp são grades sem fonte (M4/M9 — nenhuma série mark/index medida, beta real pode ser ~0), funding constante grade (M8 — funding real nasce do premium e compensa parte da perda, fora do modelo), morte só no fechamento semanal (wick do mark fora), fórmula do mark é da venue escolhida (M4), fluxo intra-época contra o gap não simulado, caminhos à mão sem história real (M9).
- **Tese 48 (prova do hedge):** criada e integrada 2026-12-12 — números verificados rodando `sim_t48_prova_hedge.py` (batem com `results_t48_prova_hedge.csv`), cenário 61 cruza os mesmos números. Ressalvas mantidas: frações de hedge faltante (0 e 0,5) e prazos (1 e 4 semanas) são grades sem fonte (M4 — probabilidade do evento não medida, precifica o prazo), nocional-alvo segue o publicado, margem/liquidação do hedge parcial e custo da prova fora do modelo, fluxo intra-janela extraindo o gap não simulado, funding constante grade (M8), se a venue tiver posição legível na cadeia `L ≈ 0` e sobra só a regra do resíduo (verificar no M4), caminhos à mão sem história real (M9).
- **Tese 49 (oráculo parado):** criada e integrada 2026-12-12 — números verificados rodando `sim_t49_oraculo_parado.py` (batem com `results_t49_oraculo_parado.csv`), cenário 62 cruza os mesmos números. Ressalvas mantidas: `r` e `f` são grades de estresse sem fonte (nenhuma série de idade de feed/heartbeat/congelamento comum no repo — M4/M9; extração por episódio, frequência não modelada, nada anualizado), episódio único com funding/settle fora, ator sem custo de capital/gás/limite de fluxo (teto da T43 cortaria o mint, não o resgate), rehedge do depósito fora, feeds com fontes independentes reduzem o congelamento comum a falha de rede/sequencer de probabilidade não medida, caminhos à mão sem história real (M9).
- **Tese 50 (ponte e margem presa):** criada e integrada 2026-12-12 — números verificados rodando `sim_t50_ponte_margem.py` (batem com `results_t50_ponte_margem.csv`), cenário 63 cruza os mesmos números. Ressalvas mantidas: `b`, demanda de resgate, perda total da margem e movimento em trânsito são grades sem fonte (nenhuma série de latência/falha de ponte no repo — M4/M7; frequência não modelada, nada anualizado), fronteira `1−b` ignora manutenção e taxa de liquidação (otimista), sem recurso é hipótese a verificar nos termos da venue (com recurso o piso não existe), funding/settle da semana da liquidação perdidos por hipótese, rendimento do buffer e custo normal da ponte fora, caminhos à mão sem história real (M9).
- **Tese 51 (margem de manutenção):** criada e integrada 2026-12-12 — números verificados rodando `sim_t51_margem_manutencao.py` (batem com `results_t51_margem_manutencao.csv`), cenário 64 cruza os mesmos números. Ressalvas mantidas: `mm`, hike, tier e taxa de liquidação são grades sem fonte (nenhuma tabela de `mm` da venue no repo — M4; a definição real muda a fórmula), execução no limite assume book contínuo e gap assume execução no pico (liquidez no salto não medida), liquidação parcial/cross-margin/rehedge intra-semana fora, picos intra-semana construídos à mão sem frequência (história intradia é M9, nada anualizado), funding constante grade (M8), caminhos à mão sem história real (M9).
- **Tese 52 (transferência direta/doação):** criada e integrada 2026-12-12 — números verificados rodando `sim_t52_doacao_direta.py` (batem com `results_t52_doacao_direta.csv`), cenário 65 cruza os mesmos números. Ressalvas mantidas: preço BTC parado em US$ 90.000 nos casos A–E (funding/settle fora; com preço andando o destino qualitativo é o mesmo, os valores não), contrafactual por saldo é modelo ERC-4626 simplificado sem virtual shares, frequência de engano/doação não medida (custo condicional por episódio, nada anualizado), outros tokens/ETH enviados ao vault e substância jurídica da devolução discricionária fora do modelo, comportamento lido do contrato local (adapter real pode mover saldo de outro jeito no settle — M4).
- **Tese 53 (custo fixo por lote/NAV mínimo):** criada e integrada 2026-12-12 — números verificados rodando `sim_t53_custo_fixo_keeper.py` (batem com `results_t53_custo_fixo_keeper.csv`), cenário 66 cruza os mesmos números. Ressalvas mantidas: grades de `F` (US$ 0,50–500/lote) sem fonte no repo (gás real da chain e mercado de keeper são M4; F pode ficar fora da grade), um lote = uma unidade de custo (lote real pode ser várias transações/ordens assíncronas, Tese 4), BTC parado isola o fixo (com NAV andando o drag percentual varia), recompensa de 0,1%/lote é a grade da T35, batching de usuários e subsídio de lançamento fora do modelo, caminhos à mão sem história real (M9).
- **Tese 54 (depeg do colateral × BTC):** criada e integrada 2026-12-12 — números verificados rodando `sim_t54_depeg_colateral.py` (batem com `results_t54_depeg_colateral.csv`), cenário 67 cruza os mesmos números. Ressalvas mantidas: grades de `d` (1–25%) sem fonte no repo (série wBTC/BTC é M4/M9; o −13% do cenário 25 é USDC, não wBTC), correlação entre depeg e movimento do BTC não modelada (d e r variam independentes), balanço na âncora sem funding/settle/margem da venue (T51 compõe por cima), venda do DOWN ao preço publicado assume comprador sem desconto (T40 pode já precificar a base), repeg e custo de unwrap fora, caminhos à mão sem história real (M9).
- **Tese 55 (congelamento pelo emissor):** criada e integrada 2026-12-12 — números verificados rodando `sim_t55_congelamento_emissor.py` (batem com `results_t55_congelamento_emissor.csv`), cenário 68 cruza os mesmos números. Ressalvas mantidas: grades de φ/ρ sem fonte no repo e poder de congelamento por ativo não verificado (M4 — a tese é condicional, não afirma o poder sobre nenhum contrato específico), BTC parado no saldo da âncora (linhas de movimento são pós-settle ilustrativas; deriva do hedge durante o congelamento é T35, desconto secundário é T40), corrida assume resgate aberto sem gate (T42/T43 cortariam), IOU do crédito congelado não desenhado, caminhos à mão sem história real (M9).
- **Tese 56 (direitos acessórios do lastro):** criada e integrada 2026-12-12 — números verificados rodando `sim_t56_direitos_acessorios.py` (batem com `results_t56_direitos_acessorios.csv`), cenário 69 cruza os mesmos números. Ressalvas mantidas: grades de `W` (1–25% do NAV) e haircut de 50% sem fonte no repo e repasse de fork/airdrop por colateral/venue não verificado (M4 — a tese é condicional), BTC parado no saldo da âncora (funding/settle fora), custo/prazo de claim e imposto fora do modelo, prêmio secundário (T40) não tabelado, IOU do claim in-kind não desenhado, caminhos à mão sem história real (M9).
- **Tese 57 (janela de migração de venue):** criada e integrada 2026-12-12 — números verificados rodando `sim_t57_migracao_venue.py` (batem com `results_t57_migracao_venue.csv`), cenário 70 cruza os mesmos números. Ressalvas mantidas: grades de movimento (±10%, +50%, +60%, ±10%/dia preso) sem fonte no repo e atomicidade fecha+abre por par de venues não verificada (M4 — a linha atômica é condicional), delta constante durante a janela (fills parciais/slippage fora), mint/resgate durante a janela não tabelados, margem de manutenção da perna dividida é T51 por cima, caminhos à mão sem história real (M9).
- **Tese 58 (chave owner comprometida):** criada e integrada 2026-12-12 — números verificados rodando `sim_t58_chave_owner.py` (batem com `results_t58_chave_owner.csv`), cenário 71 cruza os mesmos números. Ressalvas mantidas: grades de seguro (1/5/10% do NAV) e de desconto/recuperação secundária (10/25/90%) sem fonte no repo, queima por rebalance repetido condicional a o adapter real re-liquidar o nocional inteiro (M4; no mock custa zero), extorsão/posição externa/recuperação jurídica fora, pause com expiração e resgate imune são desenho proposto, não implementado, caminhos à mão sem história real (M9).
- **Tese 59 (DOWN perdido/supply fantasma):** criada e integrada 2026-12-13 — números verificados rodando `sim_t59_down_perdido.py` (batem com `results_t59_down_perdido.csv`), cenário 72 cruza os mesmos números. Ressalvas mantidas: grades de λ (1–25%), taxa de perda anual (0,1–1,0%/ano), F do keeper/prova de vida (US$ 5/50) sem fonte no repo e fração perdida inobservável por construção (perdido = dormente on-chain), BTC parado salvo nas linhas ±50% (funding/settle fora), resgate dos ativos bruto de taxa, depleção do vault fantasma linear sem custos proporcionais, sweep/prova de vida/encerramento são desenho proposto, não implementado, herança/recuperação social/escheat fora, caminhos à mão sem história real (M9).
- **Tese 60 (denominação):** criada e integrada 2026-12-13 — números verificados rodando `sim_t60_denominacao.py` (batem com `results_t60_denominacao.csv`), cenário 73 cruza os mesmos números. Ressalvas mantidas: caminhos de retorno diário constante à mão sem história real (M9), arrasto de 0,18/0,30%/dia e pacote −1,55%/ano do repo, tick de US$ 0,01 ilustrativo sem fonte de venue, funding fora salvo onde o arrasto o resume, banda/migração/preço inicial são desenho proposto, não implementado.
- **Tese 61 (fase da âncora):** criada e integrada 2026-12-13 — números verificados rodando `sim_t61_fase_ancora.py` (batem com `results_t61_fase_ancora.csv`), cenário 74 cruza os mesmos números. Ressalvas: caminhos à mão, fase uniforme e 1-de-N-cortada ilustrativos, sem história real (M9).
- **Tese 62 (liquidez secundária/AMM):** criada e integrada 2026-12-13 — números verificados rodando `sim_t62_liquidez_amm.py` (batem com `results_t62_liquidez_amm.csv`), cenário 75 cruza os mesmos números. Ressalvas: produto constante sem taxas no IL, arbitragem instantânea ao NAV, pool do tamanho do NAV como escala, grades de taxa 0,05/0,30/1,00% sem fonte de venue, liquidez concentrada e MEV (T31) fora, caminhos à mão sem história real (M9).
- **Tese 63 (fatiamento da taxa):** criada, integrada e corrigida no contrato 2026-12-13 — números verificados rodando `sim_t63_fatiamento_taxa.py` (batem com `results_t63_fatiamento_taxa.csv`), cenário 76 cruza os mesmos números, ceil aplicado em `BTCDownVault.sol` com teste novo (139 passed). Ressalvas: grades de gas sem fonte de venue, custo marginal de chamada interna não medido (M4/M9), BTC a US$ 90 mil como escala, MEV (T31) fora, caminhos à mão sem história real (M9).
- **Tese 64 (erro de oráculo dentro da banda):** criada e integrada 2026-12-13 — números verificados rodando `sim_t64_erro_oraculo_fronteira.py` (batem com `results_t64_erro_oraculo_fronteira.csv`), cenário 77 cruza os mesmos números. Ressalvas: secundário tomado como verdade (erro comum aos dois feeds é a T49), grades de x à mão sem história real (M9), payout acima do lastro e recuperação da morte falsa dependem do adapter real (M4; mock liquida no preço lido com teto no saldo), funding fora, mint bruto de taxa, banda escalada/guarda de terminal/mediana são desenho proposto, não implementado.
- **Tese 65 (vault zumbi/externalidade da saída):** criada e integrada 2026-12-13 — números verificados rodando `sim_t65_vault_zumbi.py` (batem com `results_t65_vault_zumbi.csv`), cenário 78 cruza os mesmos números. Ressalvas: grades de F ilustrativas sem fonte (T53; medir é M4), recompensa do keeper de 0,1% é grade da T35 e não parâmetro do contrato, BTC parado isola o custo fixo, saída única instantânea (sequencial com mint no meio pode reverter), funding e custos proporcionais fora, wind-down/piso/taxa internalizante são desenho proposto, não implementado.
- **Tese 66 (realimentação do fluxo):** criada e integrada 2026-12-13 — números verificados rodando `sim_t66_realimentacao_fluxo.py` (batem com `results_t66_realimentacao_fluxo.csv`), cenário 79 cruza os mesmos números. Ressalvas: η/ADV grades ilustrativas sem fonte (medir é M4), impacto linear (raiz quadrada da T43 daria outra curva), um rebalanceamento só sem mint/resgate simultâneos, agregado de outros produtos fora, fatiamento entre decaimento total e impacto permanente sem medição, caminhos à mão sem série real (M9).
- **Tese 67 (governança com supply elástico):** criada e integrada 2026-12-13 — números verificados rodando `sim_t67_governanca_supply_elastico.py` (batem com `results_t67_governanca_supply_elastico.csv`), cenário 80 cruza os mesmos números. Ressalvas: BTC parado no ida-e-volta (movimento é o caso do lock), compra de maioria ao NAV sem desconto T40/impacto/float (T62), taxa de flash loan é grade ilustrativa sem fonte, snapshot/checkpoint nas formas declaradas (implementação é desenho da Fase 3), hedge externo do lock não precificado, turnout de 10% é grade, laterais dos cenários 3 e 18 sem série real (M9).
- **Tese 68 (DOWN como colateral/loop recursivo):** criada e integrada 2026-12-13 — números verificados rodando `sim_t68_down_colateral_loop.py` (batem com `results_t68_down_colateral_loop.csv`), cenário 81 cruza os mesmos números. Ressalvas: LTV/limiar de liquidação/juros/bônus são grades ilustrativas sem fonte (medir é M4, venue nem existe para o DOWN), mint ao NAV sem desconto T40 nem impacto, liquidação instantânea sem leilão/slippage (T62), funding fora, cascata com impacto linear da T66 e fração de loopers hipotética, sem série real (M9).
- **Tese 69 (hedge de receita futura):** criada e integrada 2026-12-13 — números verificados rodando `sim_t69_hedge_receita.py` (batem com `results_t69_hedge_receita.csv`), cenário 82 cruza os mesmos números. Ressalvas: margem de perp e custo de oportunidade são grades sem fonte (M4), funding fora, desconto T40 fora, sem série real (M9), impostos/contabilidade fora.
- **Tese 70 (dólar sintético 50/50):** criada e integrada 2026-12-13 — números verificados rodando `sim_t70_dolar_sintetico.py` (batem com `results_t70_dolar_sintetico.csv`), cenário 83 cruza os mesmos números. Ressalvas: perna DOWN rende −r bruto (custos internos do vault fora, funding só como sensibilidade constante — real é correlacionado, M8), taxa spot BTC de 10 bps é grade sem fonte (M4), ajuste no preço da âncora sem slippage/desconto T40/T62, depeg igual nas duas pernas sem amplificação T54, sem série real (M9), impostos do ajuste diário fora.
- **Tese 71 (hedge cruzado de altcoin):** criada e integrada 2026-12-13 — números verificados rodando `sim_t71_hedge_cruzado.py` (batem com `results_t71_hedge_cruzado.csv`), cenário 84 cruza os mesmos números. Ressalvas: beta/sigmas são grades sem fonte (beta real varia por ativo/janela/regime; medir é M9), eps não correlacionado no modelo de variância (cauda correlacionada piora os casos C/E), DOWN rende −r bruto (custos internos, funding, desconto T40/T62 fora), rebalanceamento de h não modelado, sem série real, impostos fora.
- **Tese 72 (venda de variância):** criada e integrada 2026-12-13 — números verificados rodando `sim_t72_variancia.py` (batem com `results_t72_variancia.csv`), cenário 85 cruza os mesmos números. Ressalvas: Taylor de 2ª ordem (cauda/fronteira fora), mu=0 é grade não previsão, funding constante e não correlacionado nas grades (real é M8), custos internos/desconto T40/T62/impostos fora (o +7,57% bruto a sigma=2%/f=3bps some sob a pilha dos cenários 19/24), sem série real (M9).
- **Tese 73 (tamanho/Kelly):** criada e integrada 2026-12-13 — números verificados rodando `sim_t73_kelly.py` (batem com `results_t73_kelly.csv`), cenário 86 cruza os mesmos números. Ressalvas: Taylor/normalidade (cauda e átomo em zero fora — Kelly real pede w menor), mu/sigma/funding são grades sem série real (M9) e mu é o parâmetro que ninguém conhece (w\* é teto otimista), funding constante/não correlacionado (M8), custos internos/desconto T40/T62/impostos fora (o +0,46%/ano bruto em w\* some sob a pilha dos cenários 19/24), caixa a rendimento zero, utilidade log não vale para quem segura como seguro (T39).
- **Tese 74 (reserva anti-liquidação):** criada e integrada 2026-12-13 — números verificados rodando `sim_t74_reserva_antiliquidacao.py` (batem com `results_t74_reserva_antiliquidacao.csv`), cenário 87 cruza os mesmos números. Ressalvas: LT/bônus/juros são grades ilustrativas sem fonte (M4), DOWN bruto (funding, custos internos, desconto T40/T62 na venda no estresse e taxas fora), deploy instantâneo ao preço do choque (gap/congestionamento piora a corrida), payoff linear do desenho base sem a fronteira de liquidação do short na alta, sem série real (M9), impostos fora.
- **Tese 75 (DOWN como colateral de CDP):** criada e integrada 2026-12-13 — números verificados rodando `sim_t75_down_cdp.py` (batem com `results_t75_down_cdp.csv`), cenário 88 cruza os mesmos números. Ressalvas: LT/juros/impacto são grades ilustrativas sem fonte (M4), DOWN bruto (funding que pode compensar parte do decay, custos internos, desconto T40/T62 na venda forçada e taxas fora), payoff diário do desenho base sem a fronteira intradiária do short, sem série real (M9), impostos fora.
- **Tese 76 (short de DOWN):** criada e integrada 2026-12-13 — números verificados rodando `sim_t76_short_down.py` (batem com `results_t76_short_down.csv`), cenário 89 cruza os mesmos números. Ressalvas: LT/taxa de mint/prêmio são grades ilustrativas sem fonte (M4), equilíbrio usa a aproximação da T72 com mu = 0 e funding constante (real é M8), DOWN bruto além do funding (custos internos, desconto T40/T62 na recompra forçada e impostos fora), payoff diário do desenho base sem a fronteira intradiária do short, sem série real (M9).
- **Tese 77 (DCA em DOWN):** criada e integrada 2026-12-13 — números verificados rodando `sim_t77_dca_down.py` (batem com `results_t77_dca_down.csv`), cenário 90 cruza os mesmos números. Ressalvas: caminhos à mão sem série real (M9; a fase do ciclo é construída), taxa de mint/custo fixo/funding são grades sem fonte (M4/M8), DOWN bruto além do funding onde dito (custos internos, desconto T40/T62, impostos e rendimento do caixa não aportado fora), payoff diário do desenho base sem a fronteira intradiária do short.
- **Tese 78 (regras de saída):** criada e integrada 2026-12-13 — números verificados rodando `sim_t78_regras_saida.py` (batem com `results_t78_regras_saida.csv`), cenário 91 cruza os mesmos números. Ressalvas: caminhos à mão sem série real (M9), regras só no fechamento diário sem reentrada e caixa a zero, taxa de resgate de 10 bps é grade sem fonte (M4/M8), DOWN bruto além da taxa onde dita (custos internos, desconto T40/T62, funding e impostos fora), payoff diário do desenho base sem a fronteira intradiária do short.
- **Tese 79 (LP em AMM):** criada e integrada 2026-12-13 — números verificados rodando `sim_t79_lp_amm.py` (batem com `results_t79_lp_amm.csv`), cenário 92 cruza os mesmos números. Ressalvas: pool de produto constante sem faixa concentrada, caminhos à mão sem série real (M9), LVR é aproximação de 2ª ordem (σ constante, arbitragem contínua sem gás), taxa de 30 bps é grade sem fonte (M4), volume real/incentivos/desconto T40 fora, DOWN bruto (custos internos, funding, impostos fora), payoff diário do desenho base.
- **Tese 80 (staking das taxas):** criada e integrada 2026-12-13 — números verificados rodando `sim_t80_staking_taxas.py` (batem com `results_t80_staking_taxas.csv`), cenário 93 cruza os mesmos números. Ressalvas: turnovers/frações travadas são grades sem fonte (M4), taxas 5/10 bps são as pontas do invariante, arrasto σ²/dia é a aproximação da T72 (mu = 0, sem funding; funding real M8, série real M9), DOWN bruto além da taxa (custos internos, desconto T40/T62, impostos fora), payoff diário do desenho base.
- **Tese 81 (DOWN vs put comprada):** criada e integrada 2026-12-13 — números verificados rodando `sim_t81_down_vs_put.py` (batem com `results_t81_down_vs_put.csv`), cenário 94 cruza os mesmos números. Ressalvas: Black-Scholes europeu r = 0 sem skew/smile nem spread (put real de BTC tem skew de queda, prêmio maior; nenhuma venue cotada, M4), σ de 2%/3%/5%/dia são grades sem fonte, rolagem assume prêmio ATM constante sobre o nocional cheio, caminhos à mão sem série real (M9), DOWN bruto além da taxa onde dita (funding, custos internos, desconto T40/T62, impostos fora), payoff diário do desenho base.
- **Tese 82 (DOWN vs short perp direto):** criada e integrada 2026-12-13 — números verificados rodando `sim_t82_down_vs_perp.py` (batem com `results_t82_down_vs_perp.csv`), cenário 95 cruza os mesmos números. Ressalvas: margens/funding/taker são grades sem fonte (M4; taker 4,5 bps/lado é a grade dos cenários centrais, mint/resgate 10 bps é a ponta do invariante), liquidação grossa antes de manutenção/taxa (a real vem antes), funding sobre nocional a mercado sem ADL nem risco de venue/custódia, caminhos à mão sem série real (M9), DOWN bruto além da taxa onde dita (custos internos, funding do vault, desconto T40/T62, impostos fora), payoff diário do desenho base.
- **Tese 83 (DOWN + call comprada):** criada e integrada 2026-12-13 — números verificados rodando `sim_t83_down_call.py` (batem com `results_t83_down_call.csv`), cenário 96 cruza os mesmos números. Ressalvas: Black-Scholes europeu r = 0 sem skew/smile nem spread (call real de BTC tem skew; nenhuma venue cotada, M4), σ = 3%/dia é a grade da T81 e a paridade call=put só vale sob r = 0, call exercida só no vencimento sem venda do valor temporal nem ajuste de delta, rolagem com prêmio ATM constante sobre o nocional cheio, caminhos à mão sem série real (M9), DOWN bruto (custos internos, funding do vault, desconto T40/T62, impostos fora), payoff diário do desenho base com piso zero do NAV.
- **Tese 84 (collar sobre o DOWN):** criada e integrada 2026-12-13 — números verificados rodando `sim_t84_collar.py` (batem com `results_t84_collar.csv`), cenário 97 cruza os mesmos números. Ressalvas: Black-Scholes europeu r = 0 sem skew/smile nem spread (put real de BTC tem skew de queda, prêmio maior que o da grade — financiamento real melhor que 37,46% e custo zero abaixo do ATM; nenhuma venue cotada, M4), σ = 3%/dia é a grade da T81/T83, opções exercidas só no vencimento sem venda de valor temporal nem ajuste de delta, margem cash-secured é o extremo conservador e a de portfólio é hipótese sem venue, caminhos à mão sem série real (M9), DOWN bruto (custos internos, funding do vault, desconto T40/T62, impostos fora), payoff diário do desenho base com piso zero do NAV.
- **Tese 85 (DOWN + straddle comprado):** criada e integrada 2026-12-13 — números verificados rodando `sim_t85_down_straddle.py` (batem com `results_t85_down_straddle.csv`), cenário 98 cruza os mesmos números. Ressalvas: Black-Scholes europeu r = 0 sem skew/smile nem spread (opções reais de BTC têm skew de queda: put mais cara que call, straddle real mais caro que a grade e paridade call = put não vale; nenhuma venue cotada, M4), σ = 3%/dia é a grade da T81/T83/T84, opções exercidas só no vencimento sem venda de valor temporal nem ajuste de delta, rolagem com prêmio ATM constante sobre o nocional cheio, caminhos à mão sem série real (M9), DOWN bruto (custos internos, funding do vault, desconto T40/T62, impostos fora), payoff diário do desenho base com piso zero do NAV.
- **Tese 86 (DOWN + strangle comprado):** criada e integrada 2026-12-13 — números verificados rodando `sim_t86_down_strangle.py` (batem com `results_t86_down_strangle.csv`), cenário 99 cruza os mesmos números. Ressalvas: Black-Scholes europeu r = 0 sem skew/smile nem spread (put real de US$ 81.000 mais cara e call de US$ 99.000 mais barata que a grade com skew de queda; nenhuma venue cotada, M4), σ = 3%/dia é a grade da T81/T83/T84/T85, strikes fixos em ±10% sem varredura de distância, opções exercidas só no vencimento sem venda de valor temporal nem ajuste de delta, rolagem com prêmio constante sobre o nocional cheio, caminhos à mão sem série real (M9), DOWN bruto (custos internos, funding do vault, desconto T40/T62, impostos fora), payoff diário do desenho base com piso zero do NAV.
- **Tese 87 (DOWN + strangle vendido):** criada e integrada 2026-12-13 — números verificados rodando `sim_t87_down_strangle_vendido.py` (batem com `results_t87_down_strangle_vendido.csv`), cenário 100 cruza os mesmos números. Ressalvas: Black-Scholes europeu r = 0 sem skew/smile nem spread (com skew de queda a put real rende mais e a call menos que a grade; nenhuma venue cotada, M4), σ = 3%/dia é a grade da T81/T83/T84/T85/T86, strikes fixos em ±10% sem varredura de distância, opções exercidas só no vencimento sem margem nem liquidação intradiária (a corretora corta a cauda antes do patrimônio negativo, encerrando no pior momento), sem venda de valor temporal nem ajuste de delta, prêmio anualizado com prêmio constante sobre o nocional cheio, caminhos à mão sem série real (M9), DOWN bruto (custos internos, funding do vault, desconto T40/T62, impostos fora), payoff diário do desenho base com piso zero do NAV.
- **Tese 88 (DOWN + iron condor):** criada e integrada 2026-12-13 — números verificados rodando `sim_t88_iron_condor.py` (batem com `results_t88_iron_condor.csv`), cenário 101 cruza os mesmos números. Ressalvas: Black-Scholes europeu r = 0 sem skew/smile nem spread (puts reais rendem mais e calls menos que a grade com skew de queda, asas com spreads proporcionalmente maiores; nenhuma venue cotada, M4), σ = 3%/dia é a grade da T81/T83/T84/T85/T86/T87, strikes fixos em ±10%/±20% sem varredura de distância nem de largura, opções exercidas só no vencimento sem margem nem liquidação intradiária (a margem do condor é exigida desde o início e pode ser chamada no caminho), sem venda de valor temporal nem ajuste de delta, prêmio anualizado com prêmio constante sobre o nocional cheio, caminhos à mão sem série real (M9), DOWN bruto (custos internos, funding do vault, desconto T40/T62, impostos fora), payoff diário do desenho base com piso zero do NAV.
- **Tese 89 (DOWN + asas assimétricas):** criada e integrada 2026-12-13 — números verificados rodando `sim_t89_asas_assimetricas.py` (batem com `results_t89_asas_assimetricas.csv`), cenário 102 cruza os mesmos números. Ressalvas: Black-Scholes europeu r = 0 sem skew/smile nem spread (com skew de queda a put real custa mais e a call menos que a grade, corroendo a assimetria medida; asas com spreads proporcionalmente maiores; nenhuma venue cotada, M4), σ = 3%/dia é a grade da T81–T88, strikes fixos sem varredura além da sensibilidade log-simétrica, opções exercidas só no vencimento sem margem nem liquidação intradiária (a call nua exige margem desde o início e pode ser liquidada no caminho), prêmio anualizado com prêmio constante sobre o nocional cheio, caminhos à mão sem série real (M9), DOWN bruto (custos internos, funding do vault, desconto T40/T62, impostos fora), payoff diário do desenho base com piso zero do NAV.
- **Tese 90 (frequência do reset):** criada e integrada 2026-12-13 — números verificados rodando `sim_t90_frequencia_reset.py` (batem com `results_t90_frequencia_reset.csv`), cenário 103 cruza os mesmos números. Ressalvas: caminhos à mão sem série real (M9) — ida e volta perfeita e tendência perfeitamente suave isolam cada efeito, e a frequência ótima depende da razão variância intradiária/tendência que só a série real mede; amostras de 12h/1h sem varredura intermediária, semanal de 30 dias com último intervalo parcial de 2 dias; custo em grade (maker 1,5 bps/lado, taker 4,5 bps/lado, σ = 3%/dia, nenhuma venue cotada, M4) sem spread, impacto, funding nem custos internos, E|r| gaussiano; liquidação na fronteira C1 de +50% por intervalo sem margem de manutenção nem liquidação parcial; NAV bruto salvo a linha de custo, piso zero do desenho base.
- **Tese 91 (reset parcial λ):** criada e integrada 2026-12-13 — números verificados rodando `sim_t91_reset_parcial.py` (batem com `results_t91_reset_parcial.csv`), cenário 104 cruza os mesmos números. Ressalvas: caminhos à mão sem série real (M9) — ida e volta perfeita, tendência suave e V de dois dias isolam cada efeito, e o λ ótimo depende da razão reversão/tendência que só a série real mede; grade λ ∈ {0; 0,25; 0,5; 1} sem varredura fina nem λ dependente de estado; custo em grade maker de 1,5 bps/lado (nenhuma venue cotada, M4), giro × taxa sem compor no NAV, sem spread, impacto, funding nem custos internos; NAV bruto salvo a linha de giro/custo, piso zero do desenho base, liquidação C1 não modelada além do zero do NAV bruto.
- **Tese 92 (λ assimétrico):** criada e integrada 2026-12-13 — números verificados rodando `sim_t92_lambda_assimetrico.py` (batem com `results_t92_lambda_assimetrico.csv`), cenário 105 cruza os mesmos números. Ressalvas: caminhos à mão sem série real (M9) — retornos limpos fazem o gatilho de beta parecer melhor do que seria com retornos mistos; grade λ ∈ {0,5; 1} e um único limiar (1,25) sem varredura; NAV bruto de funding/custos salvo giro, piso zero, liquidação C1 não modelada além do zero do NAV bruto; sinal do dia conhecido no reset, sem modelar latência de execução.
- **Tese 93 (λ sob retornos mistos):** criada e integrada 2026-12-13 — números verificados rodando `sim_t93_lambda_misto.py` (batem com `results_t93_lambda_misto.csv`, semente fixa 93), cenário 106 cruza os mesmos números. Ressalvas: caminhos sintéticos lognormais iid sem série real (M9) — sem cauda gorda, agrupamento de volatilidade, gap de fim de semana nem autocorrelação; μ/σ em grade; erro de amostragem de 2.000 caminhos torna diferenças abaixo de ~0,5% não-ranking; NAV bruto salvo giro/custo em grade maker (M4), piso zero, liquidação C1 não modelada além do zero do NAV bruto.
- **Tese 94 (λ sob autocorrelação):** criada e integrada 2026-12-13 — números verificados rodando `sim_t94_lambda_autocorrelacao.py` (batem com `results_t94_lambda_autocorrelacao.csv`, semente fixa 94, autocorrelação amostral confere com φ), cenário 107 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) gaussianos sem série real (M9) — φ/σ em grade larga de estresse, não estimativa; φ fixo por 90 dias, sem cauda gorda, agrupamento de volatilidade nem gap; erro de amostragem de 2.000 caminhos torna diferenças abaixo de ~0,5% não-ranking; NAV bruto de funding/custos, piso zero, liquidação C1 não modelada além do zero do NAV bruto.
- **Tese 95 (λ adaptativo):** criada e integrada 2026-12-13 — números verificados rodando `sim_t95_lambda_adaptativo.py` (batem com `results_t95_lambda_adaptativo.csv`, semente fixa 95, oráculo idêntico ao fixo nos regimes de φ constante), cenário 108 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) gaussianos sem série real (M9) — φ = ±0,4 é grade larga e com |φ| ≲ 0,1 o erro do estimador engole o sinal; troca de regime é degrau único no dia 45, histórico prévio de 90 dias no φ inicial é generoso; diferenças abaixo de ~0,5% não são ranking; NAV bruto de funding/custos, piso zero, liquidação C1 não modelada além do zero do NAV bruto.
- **Tese 96 (λ contínuo):** criada e integrada 2026-12-13 — números verificados rodando `sim_t96_lambda_continuo.py` (batem com `results_t96_lambda_continuo.csv`, semente fixa 96, mapa e oráculo conferidos), cenário 109 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) gaussianos sem série real (M9) — φ/σ em grade; k ∈ {0,9375; 1,875} sem varredura fina nem mapa não-linear; troca de regime é degrau único no dia 45, histórico prévio de 90 dias no φ inicial é generoso; diferenças abaixo de ~0,5% não são ranking (a φ ≥ 0 o robusto é a dose, não o NAV); NAV bruto de funding/custos, piso zero, liquidação C1 não modelada além do zero do NAV bruto.
- **Tese 97 (λ com rampa curta):** criada e integrada 2026-12-13 — números verificados rodando `sim_t97_lambda_rampa.py` (batem com `results_t97_lambda_rampa.csv`, semente fixa 97, mapas e oráculo conferidos), cenário 110 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) gaussianos sem série real (M9) — φ/σ em grade; larguras {0,10; 0,15; 0,20} sem varredura fina nem janela 60; troca de regime é degrau único no dia 45, histórico prévio de 90 dias no φ inicial é generoso; diferenças abaixo de ~0,5% não são ranking (a φ ≥ 0 o robusto é a dose, não o NAV); NAV bruto de funding/custos, piso zero, liquidação C1 não modelada além do zero do NAV bruto.
- **Tese 98 (rampa fina e janela 60):** criada e integrada 2026-12-13 — números verificados rodando `sim_t98_rampa_janela.py` (batem com `results_t98_rampa_janela.csv`, semente fixa 98, mapas e oráculo conferidos), cenário 111 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) gaussianos sem série real (M9) — φ/σ em grade; troca de regime é degrau único no dia 45, taxas intermediárias não medidas, histórico prévio de 90 dias é generoso com a janela 60; diferenças abaixo de ~0,5% não são ranking (larguras finas empatam a φ = −0,1); NAV bruto de funding/custos, piso zero, liquidação C1 não modelada além do zero do NAV bruto.
- **Tese 99 (janela dupla):** criada e integrada 2026-12-13 — números verificados rodando `sim_t99_janela_dupla.py` (batem com `results_t99_janela_dupla.csv`, semente fixa 99, mapas e oráculo conferidos), cenário 112 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) gaussianos sem série real (M9) — φ/σ e períodos de troca 15/30/45 dias são grade; troca periódica determinística não é processo aleatório; histórico prévio de 90 dias generoso com janela 60/dupla; diferenças abaixo de ~0,5% não são ranking; NAV bruto de funding/custos, piso zero, liquidação C1 não modelada além do zero do NAV bruto.
- **Tese 100 (troca aleatória/Markov):** criada e integrada 2026-12-13 — números verificados rodando `sim_t100_troca_markov.py` (batem com `results_t100_troca_markov.csv`, semente fixa 100, rampa e oráculo conferidos), cenário 113 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) gaussianos sem série real (M9) — φ/σ/D em grade; Markov simétrico de dois estados com durações geométricas é o processo aleatório mais simples, não o real; comparação com a T99 entre processos diferentes (estacionário 50/50 aqui, início em −0,4 lá); diferenças abaixo de ~0,5% não são ranking; NAV bruto de funding/custos, piso zero, liquidação C1 não modelada além do zero do NAV bruto.
- **Tese 101 (durações assimétricas):** criada e integrada 2026-12-13 — números verificados rodando `sim_t101_duracoes_assimetricas.py` (batem com `results_t101_duracoes_assimetricas.csv`, semente fixa 101, rampa e oráculo conferidos, frações medianas de dias φ<0 conferem com a estacionária de cada par), cenário 114 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) gaussianos sem série real (M9) — φ/σ/pares em grade; durações geométricas sem duração mínima nem φ contínuo; captura é razão de medianas e instável com prêmio pequeno ((15,60): denominador US$ 868,37, ler com a taxa de vitória de 25,6%); diferenças abaixo de ~0,5% não são ranking; NAV bruto de funding/custos, piso zero, liquidação C1 não modelada além do zero do NAV bruto.
- **Tese 102 (forma da duração):** criada e integrada 2026-12-14 — números verificados rodando `sim_t102_forma_duracao.py` (batem com `results_t102_forma_duracao.csv`, semente fixa 102, médias de duração conferidas analítica e empiricamente, trocas medianas 3 e fração de dias φ<0 entre 49,4% e 50,0% em todas as formas), cenário 115 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) gaussianos sem série real (M9) — φ/σ/formas em grade; janela (30) igual à duração média (30) maximiza a ressonância da FIXO e janela menor sob duração regular não foi medida; φ e durações simétricos entre regimes; captura é razão de medianas; diferenças abaixo de ~0,5% não são ranking; NAV bruto de funding/custos, piso zero, liquidação C1 não modelada além do zero do NAV bruto.
- **Tese 103 (janela curta):** criada e integrada 2026-12-14 — números verificados rodando `sim_t103_janela_curta.py` (batem com `results_t103_janela_curta.csv`, semente fixa 103, trocas medianas 3 e fração de dias φ<0 de 50,0% nas três formas), cenário 116 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) gaussianos sem série real (M9) — φ/σ/formas/janelas em grade; janela < 10 e rampa mais larga com janela curta não medidas; φ e durações simétricos entre regimes; captura é razão de medianas; diferenças abaixo de ~0,5% não são ranking; NAV bruto de funding/custos, piso zero, liquidação C1 não modelada além do zero do NAV bruto.
- **Tese 104 (janela mínima e rampa larga):** criada e integrada 2026-12-14 — números verificados rodando `sim_t104_janela_minima.py` (batem com `results_t104_janela_minima.csv`, semente fixa 104, trocas medianas 3 e fração de dias φ<0 de 50,0% nas três formas), cenário 117 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) gaussianos sem série real (M9) — φ/σ/formas/janelas/larguras em grade; φ e durações simétricos entre regimes; captura é razão de medianas; diferenças abaixo de ~0,5% não são ranking (células 7/10 empatam); NAV bruto de funding/custos, piso zero, liquidação C1 não modelada além do zero do NAV bruto.
- **Tese 105 (custo do giro precificado):** criada e integrada 2026-12-14 — números verificados rodando `sim_t105_custo_giro.py` (batem com `results_t105_custo_giro.csv`, semente fixa 105, trocas medianas 3 nas três formas, fração de dias φ<0 de 50,0%/48,9%/50,0%), cenário 118 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) gaussianos sem série real (M9) — φ/σ/formas/custos em grade; custo linear em |trade| sem custo fixo por trade (keeper/gas pode inverter o sinal), cobrado após o dimensionamento; funding fora; captura é razão de medianas e sobe com o custo porque a referência λ = 1 cai mais, não porque a regra ganhe; diferenças abaixo de ~0,5% não são ranking; piso zero, liquidação C1 não modelada além do zero do NAV.
- **Tese 106 (custo fixo por chamada):** criada e integrada 2026-12-14 — números verificados rodando `sim_t106_custo_fixo.py` (batem com `results_t106_custo_fixo.csv`, semente fixa 106, trocas medianas 3 nas três formas, fração de dias φ<0 de 48,9%/50,0%/50,0%), cenário 119 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) gaussianos sem série real (M9) — φ/σ/formas/F/bandas em grade, F não é cotação de keeper/gas (M4); fixo e linear não combinados; banda sobre |trade-alvo| e oráculo com banda não medido (captura >100% a F = 50 mede a régua); se a chamada diária já acontece por outro motivo, o F marginal é ~zero; gas estocástico correlacionado com volatilidade e delta derivado/fronteira de liquidação não modelados; diferenças abaixo de ~0,5% não são ranking; piso zero, liquidação C1 não modelada além do zero do NAV.
- **Tese 107 (custo combinado, oráculo com banda):** criada e integrada 2026-12-14 — números verificados rodando `sim_t107_custo_combinado.py` (batem com `results_t107_custo_combinado.csv`, semente fixa 107, trocas medianas 3 nas três formas, fração de dias φ<0 de 48,9%/50,0%/50,0%), cenário 120 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) gaussianos sem série real (M9) — φ/σ/formas/F/c/banda em grade, F/c não são cotação (M4); funding fora; banda sobre |trade-alvo|; F marginal ~zero se a chamada diária já acontece por outro motivo; gas estocástico correlacionado e delta derivado/fronteira de liquidação não modelados; captura é razão de medianas contra o ORAB3; diferenças abaixo de ~0,5% não são ranking; piso zero, liquidação C1 não modelada além do zero do NAV.
- **Tese 108 (banda sobre o desvio de delta):** criada e integrada 2026-12-14 — números verificados rodando `sim_t108_banda_delta.py` (batem com `results_t108_banda_delta.csv`, semente fixa 108, trocas medianas 3 e fração de dias φ<0 de 50,0% nas três formas, λ = 1 bandas idênticas em self-check), cenário 121 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) gaussianos sem série real (M9) — φ/σ/formas/F/c/bandas em grade, F/c não são cotação (M4); funding fora; desvio medido no fechamento diário, pico intradia maior; F marginal ~zero se a chamada diária já acontece por outro motivo; gas estocástico correlacionado e fronteira de liquidação com delta derivado não modelados; captura é razão de medianas e só legível contra oráculo da mesma política de chamada; diferenças abaixo de ~0,5% não são ranking; piso zero, liquidação C1 não modelada além do zero do NAV.
- **Tese 109 (gas correlacionado):** criada e integrada 2026-12-14 — números verificados rodando `sim_t109_gas_correlacionado.py` (batem com `results_t109_gas_correlacionado.csv`, semente fixa 109, trocas medianas 3 nas três formas, fração de dias φ<0 de 51,1%/50,0%/50,0%, três modos com o mesmo F médio em self-check), cenário 122 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) gaussianos sem série real (M9) — φ/σ/formas/F̄/c e a forma da correlação (LIN/QUAD determinística em |r|) em grade, F̄ não é cotação (M4); funding fora; F marginal ~zero se a chamada diária já acontece por outro motivo; espera intradia pelo gas cair não modelada; fronteira de liquidação com delta derivado não medida; captura é razão de medianas contra o oráculo do mesmo modo; diferenças abaixo de ~0,5% não são ranking; piso zero, liquidação C1 não modelada além do zero do NAV.
- **Tese 110 (espera pelo gas):** criada e integrada 2026-12-14 — números verificados rodando `sim_t110_espera_gas.py` (batem com `results_t110_espera_gas.csv`, semente fixa 110, trocas medianas 3 e fração de dias φ<0 de 50,0% nas três formas, E1 adia salto +6% e paga F=0 e teto de 20% força salto +10% em self-check), cenário 123 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) gaussianos sem série real (M9) — φ/σ/formas/F̄/c, forma da correlação, limiar 1,5×, espera máxima e teto de 20% em grade, F̄ não é cotação (M4); espera diária é proxy pessimista da espera intradia; funding fora; F marginal ~zero se a chamada diária já acontece por outro motivo; fronteira de liquidação durante a espera não medida além do teto; equilíbrio por interpolação linear entre dois F̄; captura é razão de medianas contra oráculo sem espera; diferenças abaixo de ~0,5% não são ranking; piso zero, liquidação C1 não modelada além do zero do NAV.
- **Tese 111 (limiar e teto da espera):** criada e integrada 2026-12-14 — números verificados rodando `sim_t111_limiar_teto_espera.py` (batem com `results_t111_limiar_teto_espera.csv`, semente fixa 111, trocas medianas 3 nas três formas, fração de dias φ<0 de 50,0%/50,0%/50,6%, limiar 3,0× e teto 10% não adiam salto +6% e teto 30% adia salto +10% em self-check), cenário 124 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) gaussianos sem série real (M9) — φ/σ/formas/F̄/c, forma da correlação e grade limiar × teto em grade, F̄ não é cotação (M4); limiar < 1,0×, teto > 30%, BD12 com espera e c ≠ 10 bps fora da grade; espera diária é proxy pessimista da espera intradia; vencedor de grade tem viés de seleção; funding fora; F marginal ~zero se a chamada diária já acontece por outro motivo; fronteira de liquidação durante a espera não medida além do teto; captura é razão de medianas contra oráculo sem espera; diferenças abaixo de ~0,5% não são ranking; piso zero, liquidação C1 não modelada além do zero do NAV.
- **Tese 112 (limiar abaixo de 1,0×):** criada e integrada 2026-12-14 — números verificados rodando `sim_t112_limiar_baixo_espera.py` (batem com `results_t112_limiar_baixo_espera.csv`, semente fixa 112, trocas medianas 3 nas três formas, fração de dias φ<0 de 48,9%/50,0%/50,0%, CONST limiar 0 adia sempre e dia +2% LIN separa limiares 0,75×/0,5× em self-check), cenário 125 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) gaussianos sem série real (M9) — φ/σ/formas/F̄/c, forma da correlação e grade limiar × teto em grade, F̄ não é cotação (M4); banda larga sem espera com chamadas casadas, BD12 com espera e c ≠ 10 bps fora da grade; espera diária é proxy pessimista da espera intradia; vencedor de grade tem viés de seleção; funding fora; F marginal ~zero se a chamada diária já acontece por outro motivo; fronteira de liquidação durante a espera não medida além do teto; captura é razão de medianas contra oráculo sem espera; diferenças abaixo de ~0,5% não são ranking; piso zero, liquidação C1 não modelada além do zero do NAV.
- **Tese 113 (banda larga casada):** criada e integrada 2026-12-14 — números verificados rodando `sim_t113_banda_larga_casada.py` (batem com `results_t113_banda_larga_casada.csv`, semente fixa 113, trocas medianas 3 nas três formas, fração de dias φ<0 de 50,0% nas três, BT9/BD12 chamam e BD18 não no salto +6%, CAD2 só checa dias pares e CAD2LIVRE chama 45× em self-check), cenário 126 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) gaussianos sem série real (M9) — φ/σ/formas/F̄/c, forma da correlação e larguras/cadências em grade, F̄ não é cotação (M4); BT12/BT15, banda larga com espera e c ≠ 10 bps fora da grade; espera diária é proxy pessimista da espera intradia; vencedor de grade tem viés de seleção e o empate BT6 × limiar 0 está dentro do ruído; parte do ganho da banda larga é dose de λ, não economia de custo; funding fora; F marginal ~zero se a chamada diária já acontece por outro motivo; fronteira de liquidação com delta derivado não medida além do desvio médio; captura é razão de medianas contra oráculo sem espera; diferenças abaixo de ~0,5% não são ranking; piso zero, liquidação C1 não modelada além do zero do NAV.
- **Tese 114 (largura extrema e espera):** criada e integrada 2026-12-14 — números verificados rodando `sim_t114_largura_extrema_espera.py` (batem com `results_t114_largura_extrema_espera.csv`, semente fixa 114, trocas medianas 3 e fração de dias φ<0 de 50,0% nas três formas, BT12 chama e BT15 não no salto +6%, BT18 chama no salto +10%, desvio máximo BT15 de 12,8% no salto +6% e zero sem movimento, BT6 com espera adia e paga F=0 em self-check), cenário 127 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) gaussianos sem série real (M9) — φ/σ/formas/F̄/c, forma da correlação e larguras/esperas em grade, F̄ não é cotação (M4); BT24+, espera intradia de verdade, teto de desvio com keeper intradia e c ≠ 10 bps fora da grade; espera diária é proxy pessimista da espera intradia; vencedor de grade tem viés de seleção; desvio máximo só no fechamento diário pós-decisão, pico intradia maior; parte do ganho da banda larga é dose de λ até BT9–BT12, não economia de custo; funding fora; F marginal ~zero se a chamada diária já acontece por outro motivo; fronteira de liquidação com delta derivado não medida além do desvio; captura é razão de medianas contra oráculo sem espera; diferenças abaixo de ~0,5% não são ranking; piso zero, liquidação C1 não modelada além do zero do NAV.
- **Tese 115 (banda larga com teto de desvio):** criada e integrada 2026-12-14 — números verificados rodando `sim_t115_banda_teto_desvio.py` (batem com `results_t115_banda_teto_desvio.csv`, semente fixa 115, trocas medianas 3 nas três formas, fração de dias φ<0 de 51,1%/50,0%/50,0%, híbrido BT9+teto10 chama no salto +6% com λ=0,25 e teto15 não, desvio pós-decisão de 9,6% após trade parcial e teto20 chama no salto +10% em self-check), cenário 128 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) gaussianos sem série real (M9) — φ/σ/formas/F̄/c, forma da correlação e bandas/tetos em grade, F̄ não é cotação (M4); teto com keeper intradia, teto < 15%, BT15/BT18 com teto, reset total só no gatilho de teto e c ≠ 10 bps fora da grade; vencedor de grade tem viés de seleção e a dominância BT12D20 × BT6 tem células dentro do ruído; desvio máximo só no fechamento diário pós-decisão, pico intradia maior e teto nominal vazado pelo trade parcial; parte do ganho da banda larga é dose de λ, não economia de custo; funding fora; F marginal ~zero se a chamada diária já acontece por outro motivo; fronteira de liquidação com delta derivado não medida além do desvio; captura é razão de medianas contra oráculo sem teto; diferenças abaixo de ~0,5% não são ranking; piso zero, liquidação C1 não modelada além do zero do NAV.
- **Tese 116 (reset total no gatilho de teto):** criada e integrada 2026-12-14 — números verificados rodando `sim_t116_reset_teto.py` (batem com `results_t116_reset_teto.csv`, semente fixa 116, trocas medianas 3 nas três formas, fração de dias φ<0 de 48,9%/50,0%/50,0%, reset zera o desvio pós-decisão no salto +10% com λ=0,25 e não dispara quando só a banda chama no salto +6% em self-check), cenário 129 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas (M4), keeper intradia, teto < 15%, BT15/BT18 com teto/reset, reset parcial reforçado e c ≠ 10 bps fora da grade, sinal robusto é p90 e fração vencendo o L1 (72/72), não o NAV mediano.
- **Tese 117 (reset parcial reforçado no teto):** criada e integrada 2026-12-14 — números verificados rodando `sim_t117_reset_parcial_teto.py` (batem com `results_t117_reset_parcial_teto.csv`, semente fixa 117, trocas medianas 3 e fração de dias φ<0 de 50,0% nas três formas, pisos 0,50/0,75/0,90 deixam 11,1%/5,6%/2,2% pós-decisão no salto +10% com λ=0,25 em self-check), cenário 130 cruza os mesmos números; sufixo H nas linhas de disparos corrige a colisão de chaves do CSV da T116 (regenerado, números inalterados). Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas (M4), piso < 0,50, piso adaptativo, teto < 15%, BT6/BT15/BT18 com piso e c ≠ 10 bps fora da grade, sinal robusto é p90 já no Q50 e fração vencendo o L1 (36/36 por piso), não o NAV mediano.
- **Tese 118 (piso baixo e adaptativo no teto):** criada e integrada 2026-12-14 — números verificados rodando `sim_t118_piso_baixo_adaptativo.py` (batem com `results_t118_piso_baixo_adaptativo.csv`, semente fixa 118, trocas medianas 3 e fração de dias φ<0 de 50,0% nas três formas, Q25 não reforça, Q35/Q50 deixam 14,4%/11,1% pós-decisão no salto +10% com λ=0,25 e A75/A50 mantêm o resíduo-alvo no salto +20% onde o Q50 deixa 25,6% e dispara de novo em self-check), cenário 131 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas (M4), piso fixo entre 0,35 e 0,50, resíduo fora de {50%; 75%}, teto < 15%, BT6/BT15/BT18 com piso e c ≠ 10 bps fora da grade, sinal robusto é Q25 idêntico ao parcial, p90 do Q35 acima do teto e o do A75/A50 no teto, não o NAV mediano.
- **Tese 119 (resíduo adaptativo fino no teto):** criada e integrada 2026-12-14 — números verificados rodando `sim_t119_residuo_adaptativo_fino.py` (batem com `results_t119_residuo_adaptativo_fino.csv`, semente fixa 119, trocas medianas 3 e fração de dias φ<0 de 50,0% nas três formas, A90 mantém resíduo ~18,5% no salto +20% sem re-disparo e vale a rampa no salto +10%, A100 mira o teto, o F empurra acima e re-dispara em self-check), cenário 132 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas (M4), resíduo entre 90% e 100%, teto < 15%, BT6/BT15/BT18 com resíduo e c ≠ 10 bps fora da grade, sinal robusto é p90 no teto até A90 e acima dele no A100 e a troca giro × confiabilidade monotônica no resíduo, não o NAV mediano.
- **Tese 120 (reforço também na banda):** criada e integrada 2026-12-14 — números verificados rodando `sim_t120_reforco_banda.py` (batem com `results_t120_reforco_banda.csv`, semente fixa 120, trocas medianas 3 e fração de dias φ<0 de 50,0% nas três formas, Q75B deixa ~3,2% pós-decisão no salto +6% de banda onde o Q75 só-teto deixa ~4,8% e Q50B iguala o Q50 no salto +10% de teto em self-check), cenário 133 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas (M4), resíduo adaptativo também na banda, piso entre 0,50 e 0,75, teto < 15%, BT6/BT15/BT18 com reforço e c ≠ 10 bps fora da grade, sinal robusto é a redundância aritmética do Q50B e a troca giro × confiabilidade do Q75B/Q90B, não o NAV mediano.
- **Tese 121 (largura da banda com reforço):** criada e integrada 2026-12-14 — números verificados rodando `sim_t121_largura_reforco.py` (batem com `results_t121_largura_reforco.csv`, semente fixa 121, trocas medianas 3 e fração de dias φ<0 de 50,0% nas três formas, BT6D20Q75B deixa ~3,2% pós-decisão no salto +6% onde BT15D20/BT18D20 nem chamam e carregam ~12,8%, e no salto +10% de teto o BT18D20Q75B deixa ~5,6% contra ~16,7% do parcial em self-check), cenário 134 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas (M4), teto ≠ 20% nas larguras extremas, resíduo adaptativo também na banda, piso entre 0,50 e 0,75 e c ≠ 10 bps fora da grade, sinal robusto é a escada largura × desvio médio com p90 imóvel e a inversão com o F̄, não o NAV mediano.
- **Tese 122 (teto nas larguras extremas):** criada e integrada 2026-12-14 — números verificados rodando `sim_t122_teto_extremos.py` (batem com `results_t122_teto_extremos.csv`, semente fixa 122, trocas medianas 3 e fração de dias φ<0 de 50,0% nas três formas, BT6D15Q75B deixa ~3,2% pós-decisão no salto +6% sem disparo onde BT15D15 nem chama e carrega ~12,8%, BT15D25/BT18D25 nem chamam no salto +10% e carregam 22,2% e o BT6D15A75 mira resíduo de 11,25% em self-check), cenário 135 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas (M4), teto fora de {15%; 20%; 25%}, resíduo adaptativo também na banda, piso entre 0,50 e 0,75 e c ≠ 10 bps fora da grade, sinal robusto é o p90 seguindo o teto e o BT15D15 perdendo nos outros eixos, não o NAV mediano.
- **Tese 123 (resíduo adaptativo na banda):** criada e integrada 2026-12-14 — números verificados rodando `sim_t123_residuo_banda.py` (batem com `results_t123_residuo_banda.csv`, semente fixa 123, trocas medianas 3 e fração de dias φ<0 de 50,0% nas três formas, BT6D20A75B mira 4,5% e A50B 3,0% pós-decisão no salto +6%, BT9D20A75B mira 6,75% nos saltos +10%/+20% onde o Q75B deixa ~5,6%/~12,5% e BT15D20A75B nem chama no salto +6% em self-check), cenário 136 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas (M4), alvo absoluto desacoplado da banda, alvo entre 75% e 100% da banda, piso entre 0,50 e 0,75 e c ≠ 10 bps fora da grade, sinal robusto é o empate A75B≈Q75B no BT9 e o A100B idêntico ao A75 no BT15, não o NAV mediano.
- **Tese 124 (alvo absoluto de resíduo):** criada e integrada 2026-12-14 — números verificados rodando `sim_t124_residuo_absoluto.py` (batem com `results_t124_residuo_absoluto.csv`, semente fixa 124, trocas medianas 3 e fração de dias φ<0 de 50,0–51,1% nas três formas, BT6D20U45 mira 4,5% e U675/U90 não mordem além da rampa no salto +6%, BT9D20U675 mira 6,75% no salto +10% e BT15D20U675 mira 6,75% no salto +20% onde o A75B mira 11,25% em self-check), cenário 137 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas (M4), alvo absoluto entre os pontos da grade, alvo absoluto também no teto, piso entre 0,50 e 0,75 e c ≠ 10 bps fora da grade, sinal robusto são as identidades exatas, o resgate da dose no BT15 sem resgate da banda e o barateamento no BT6, não o NAV mediano.
- **Tese 125 (alvo absoluto só no teto):** criada e integrada 2026-12-14 — números verificados rodando `sim_t125_residuo_absoluto_teto.py` (batem com `results_t125_residuo_absoluto_teto.csv`, semente fixa 125, trocas medianas 3 e fração de dias φ<0 de 50,0% nas três formas, UT675 não morde fora do teto no salto +6% e mira 6,75% no salto +10%, U90T45 mira 9,0%/4,5% nos degraus banda/teto e UT15 = A75 no salto +20% em self-check), cenário 138 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas (M4), alvo só-teto entre 4,5% e 6,75%, teto ≠ 20% com alvo absoluto, piso entre 0,50 e 0,75 e c ≠ 10 bps fora da grade, sinal robusto são as igualdades exatas UT675 = U675 no BT15 e U90T45 = UT45 no BT9/BT15 e o UT45 ganhando fração vencendo em 10–11 de 12 por largura, não o NAV mediano.
- **Tese 126 (teto ≠ 20% com alvo absoluto):** criada e integrada 2026-12-14 — números verificados rodando `sim_t126_teto_alvo_absoluto.py` (batem com `results_t126_teto_alvo_absoluto.csv`, semente fixa 126, trocas medianas 3 nas três formas e fração de dias φ<0 de 48,9% GEOM / 50,0% MIN25/FIXO, BT9D15UT675 mira 6,75% e A75 mira 11,25% no salto +10%, BT9D25 não chama no salto +10% com ou sem UT45, UT1125 = A75 a teto 15% e UT1875 = A75 a teto 25% no salto +20% em self-check), cenário 139 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas (M4), teto entre 15% e 25%, alvo só-teto entre 4,5% e 6,75%, piso entre 0,50 e 0,75 e c ≠ 10 bps fora da grade, sinal robusto são o p90 seguindo o teto, o D15 ganhando fração vencendo e perdendo NAV nas 12 células e o D25/UT45 não resgatando a fração vencendo, não o NAV mediano.
- **Tese 127 (custo proporcional c):** criada e integrada 2026-12-14 — números verificados rodando `sim_t127_custo_proporcional.py` (batem com `results_t127_custo_proporcional.csv`, semente fixa 127, trocas medianas 3 nas três formas e fração de dias φ<0 de 48,9% GEOM / 50,0% MIN25 / 51,1% FIXO, identidade de c no salto único +10% — chamadas/giro independem de c e o NAV cai exatamente c × giro — em self-check), cenário 140 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas/venue (M4), c > 40 bps, c superlinear no tamanho, rebate maker, teto entre 15% e 25%, alvo só-teto entre 4,5% e 6,75% e piso entre 0,50 e 0,75 fora da grade, sinal robusto é a ausência de inversão de ranking entre 5 e 40 bps e o p90 imóvel em c, não o NAV mediano.
- **Tese 128 (impacto superlinear):** criada e integrada 2026-12-14 — números verificados rodando `sim_t128_impacto_superlinear.py` (batem com `results_t128_impacto_superlinear.csv`, semente fixa 128, trocas medianas 3 e fração de dias φ<0 de 50,0% nas três formas, identidades de c e de γ no salto único +10% — γ = 0 reproduz o linear exato e o NAV cai exatamente c·giro + γ·giro²/NAV pré-custo — em self-check), cenário 141 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas/venue (M4), γ > 0,08, forma raiz-quadrada de impacto, impacto como fração do NAV (capacidade T43), fracionamento/TWAP dentro da chamada, c correlacionado com |r|, rebate maker, teto entre 15% e 25%, alvo só-teto entre 4,5% e 6,75% e piso entre 0,50 e 0,75 fora da grade, sinal robusto é a erosão monotônica do UT45 em γ (8→7→5→2 células) e o p90 imóvel, não o NAV mediano.
- **Tese 129 (fracionamento/TWAP):** criada e integrada 2026-12-14 — números verificados rodando `sim_t129_fracionamento_twap.py` (batem com `results_t129_fracionamento_twap.csv`, semente fixa 129, trocas medianas 3 e fração de dias φ<0 de 50,0–50,6% nas três formas, identidades de c, de γ e de fatias no salto único +10% — n = 1 reproduz a T128, n = 4 corta o impacto por 4, NAV monotônico em n — em self-check), cenário 142 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas/venue (M4), hedge parcial e preço durante o TWAP não modelados, impacto permanente vs temporário não distinguidos, forma raiz-quadrada de impacto, impacto como fração do NAV (capacidade T43), s* é razão de medianas, c correlacionado com |r|, rebate maker, teto entre 15% e 25%, alvo só-teto entre 4,5% e 6,75% e piso entre 0,50 e 0,75 fora da grade, sinal robusto é a recuperação monotônica do UT45 em n e o s* da banda uma ordem de grandeza acima do L1, não o NAV mediano.
- **Tese 130 (impacto permanente vs. temporário):** criada e integrada 2026-12-14 — números verificados rodando `sim_t130_impacto_permanente.py` (batem com `results_t130_impacto_permanente.csv`, semente fixa 130, trocas medianas 3 e fração de dias φ<0 de 50,0–51,1% nas três formas, identidades de permanente no salto único +10% — p = 1 torna n irrelevante, p = 0 reproduz a T129, economia a p = 0,5 é metade da de p = 0 — em self-check), cenário 143 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas/venue (M4), p estilizado (permanente real pode ser descoberta de preço), hedge parcial e preço durante o TWAP não modelados, forma raiz-quadrada de impacto, impacto como fração do NAV (capacidade T43), s* é razão de medianas, c correlacionado com |r|, rebate maker, γ ≠ 0,08 com p > 0, teto entre 15% e 25%, alvo só-teto entre 4,5% e 6,75% e piso entre 0,50 e 0,75 fora da grade, sinal robusto é o escalonamento (1−p) da economia/s* e o p90 imóvel — a contagem de células do UT45 divergiu entre sementes (T129 9–10/12 × T130 4–6/12 a p = 0), não é ranking.
- **Tese 131 (impacto raiz-quadrada/Almgren):** criada e integrada 2026-12-14 — números verificados rodando `sim_t131_impacto_raiz.py` (batem com `results_t131_impacto_raiz.csv`, semente fixa 131, trocas medianas 3 e fração de dias φ<0 de 48,9–50,0% nas três formas, identidades da raiz no salto único +10% — casamento exato a trade = 10% do NAV, razão √2 a 5%, fatiar por 4 corta o custo da raiz pela metade — em self-check), cenário 144 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas/venue (M4), ponto de casamento de 10% é escolha da grade (outro ponto muda o nível relativo), expoente entre 3/2 e 2 e p > 0 sob a raiz fora da grade, hedge parcial e preço durante o TWAP não modelados, impacto como fração do NAV (capacidade T43), s* é razão de medianas, c correlacionado com |r|, rebate maker, teto entre 15% e 25%, alvo só-teto entre 4,5% e 6,75% e piso entre 0,50 e 0,75 fora da grade, sinal robusto é o s* da raiz ~metade do quadrático, a vantagem da banda alargando sob Almgren casado a 10% e o p90 imóvel — contagem de células do UT45 é ruído de limiar, não ranking.
- **Tese 132 (ponto de casamento do impacto raiz):** criada e integrada 2026-12-14 — números verificados rodando `sim_t132_casamento_raiz.py` (batem com `results_t132_casamento_raiz.csv`, semente fixa 132, trocas medianas 3 e fração de dias φ<0 de 50,0% nas três formas, identidades do casamento em m = 5/10/20% — casamento exato a trade = m, razão √(m/x), κ crescente em m, fatiar por 4 corta a raiz pela metade — em self-check, e R20 n = 4 ≡ R05 n = 1 exato no CSV), cenário 145 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas/venue (M4), γ-eq fixo em 0,08, expoente entre 3/2 e 2 e p > 0 sob a raiz fora da grade, hedge parcial e preço durante o TWAP não modelados, impacto como fração do NAV (capacidade T43), s* é razão de medianas, c correlacionado com |r|, rebate maker, teto entre 15% e 25%, alvo só-teto entre 4,5% e 6,75% e piso entre 0,50 e 0,75 fora da grade, sinal robusto é a vantagem da banda crescendo com m, o s* ∝ √m abaixo do quadrático e o p90 imóvel — contagem de células do UT45 é ruído de limiar, não ranking.
- **Tese 133 (expoente do impacto entre 3/2 e 2):** criada e integrada 2026-12-14 — números verificados rodando `sim_t133_expoente_impacto.py` (batem com `results_t133_expoente_impacto.csv`, semente fixa 133, trocas medianas 3 e fração de dias φ<0 de 48,9–50,0% nas três formas, identidades do expoente em α = 1,5/1,75/2,0 — casamento exato a trade = m = 10% do NAV, razão (m/x)^(2−α), α menor cobra mais abaixo de m e menos acima, fatiar por 4 corta por 1/2, ~0,354 e 1/4 — em self-check), cenário 146 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas/venue (M4), γ-eq fixo em 0,08 e m fixo em 10% (m ≠ 10% com α ≠ 3/2 fora da grade), p > 0 sob α < 2 fora da grade, hedge parcial e preço durante o TWAP não modelados, impacto como fração do NAV (capacidade T43), s* é razão de medianas, c correlacionado com |r|, rebate maker, teto entre 15% e 25%, alvo só-teto entre 4,5% e 6,75% e piso entre 0,50 e 0,75 fora da grade, sinal robusto é a interpolação monótona sem inversão, o s* subindo com α e o p90 imóvel — contagem de células do UT45 é ruído de limiar, não ranking.
- **Tese 134 (impacto permanente sob α < 2):** criada e integrada 2026-12-14 — números verificados rodando `sim_t134_permanente_expoente.py` (batem com `results_t134_permanente_expoente.csv`, semente fixa 134, trocas medianas 3 e fração de dias φ<0 de 50,0–50,6% nas três formas, identidades do permanente em α = 1,5/1,75 — n = 1 qualquer p igual, p = 1 qualquer n igual a n = 1, custo a p = 0,5 pelo fator 0,5 + 0,5/n^(α−1) — em self-check, células redundantes não simuladas), cenário 147 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas/venue (M4), γ-eq fixo em 0,08 e m fixo em 10% (m ≠ 10% com α ≠ 3/2 fora da grade), p fino (0,25/0,75) fora da grade e p estilizado, hedge parcial e preço durante o TWAP não modelados, impacto como fração do NAV (capacidade T43), s* é razão de medianas, c correlacionado com |r|, rebate maker, teto entre 15% e 25%, alvo só-teto entre 4,5% e 6,75% e piso entre 0,50 e 0,75 fora da grade, sinal robusto é a razão ~0,53 do desconto (1−p) nos dois α, o UT45 abaixo da âncora em todo p e o p90 imóvel — contagem de células do UT45 é ruído de limiar, não ranking.
- **Tese 135 (p fino sob α < 2):** criada e integrada 2026-12-14 — números verificados rodando `sim_t135_p_fino.py` (batem com `results_t135_p_fino.csv`, semente fixa 135, trocas medianas 3 e fração de dias φ<0 de 50,0% nas três formas, identidades do permanente em α = 1,5/1,75 — n = 1 qualquer p igual, p = 1 qualquer n igual a n = 1, custo a p ∈ {0,25; 0,5; 0,75} pelo fator p + (1−p)/n^(α−1) — em self-check, células redundantes não simuladas), cenário 148 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas/venue (M4), γ-eq fixo em 0,08 e m fixo em 10% (m ≠ 10% com α ≠ 3/2 fora da grade) e p estilizado, hedge parcial e preço durante o TWAP não modelados, impacto como fração do NAV (capacidade T43), s* é razão de medianas, c correlacionado com |r|, rebate maker, teto entre 15% e 25%, alvo só-teto entre 4,5% e 6,75% e piso entre 0,50 e 0,75 fora da grade, sinal robusto é a razão seguindo (1−p) nos quartos nos dois α e o p90 imóvel — contagem de células do UT45 oscilou entre as sementes 134 e 135, não é ranking.
- **Tese 136 (ponto de casamento m sob α < 2):** criada e integrada 2026-12-14 — números verificados rodando `sim_t136_casamento_alfa.py` (batem com `results_t136_casamento_alfa.csv`, semente fixa 136, trocas medianas 3 nas três formas, fração de dias φ<0 de 51,1%/50,0%/50,0%, identidades do casamento em α = 1,5/1,75 e m = 5/10/20% — casamento exato a trade = m, coeficiente escala com (m/0,10)^(2−α), n = 1 qualquer p igual, custo a p = 0,5 pelo fator 0,5 + 0,5/n^(α−1) — em self-check, células redundantes não simuladas, e A150M20P00 n = 4 ≡ A150M05P00 n = 1 exato no CSV), cenário 149 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas/venue (M4), γ-eq fixo em 0,08 (γ-eq ≠ 0,08 sob α < 2 fora da grade), p fino sob m ≠ 10% e n = 8 fora da grade e p estilizado, hedge parcial e preço durante o TWAP não modelados, impacto como fração do NAV (capacidade T43), s* é razão de medianas, c correlacionado com |r|, rebate maker, teto entre 15% e 25%, alvo só-teto entre 4,5% e 6,75% e piso entre 0,50 e 0,75 fora da grade, sinal robusto é a razão seguindo (m/0,10)^(2−α) nos dois α e o p90 imóvel — contagem de células do UT45 trocou de sinal entre as sementes 134, 135 e 136, não é ranking.
- **Tese 137 (nível γ-eq sob α < 2):** criada e integrada 2026-12-14 — números verificados rodando `sim_t137_gamma_alfa.py` (batem com `results_t137_gamma_alfa.csv`, semente fixa 137, trocas medianas 3 nas três formas, fração de dias φ<0 de 50,0% nas três, identidades do nível γ em α = 1,5/1,75 — custo linear em γ = 0,04/0,08/0,16, casamento exato a trade = m = 10%, n = 1 qualquer p igual, custo a p = 0,5 pelo fator 0,5 + 0,5/n^(α−1) — em self-check, células redundantes não simuladas), cenário 150 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas/venue (M4), γ fino (0,02/0,12), m ≠ 10% sob γ ≠ 0,08, p fino sob γ ≠ 0,08 e n = 8 fora da grade e p estilizado, hedge parcial e preço durante o TWAP não modelados, impacto como fração do NAV (capacidade T43), s* é razão de medianas, c correlacionado com |r|, rebate maker, teto entre 15% e 25%, alvo só-teto entre 4,5% e 6,75% e piso entre 0,50 e 0,75 fora da grade, sinal robusto é a razão seguindo γ nos dois α, a vantagem crescendo com γ e o p90 imóvel — contagem de células do UT45 trocou de sinal entre as sementes 134–137, não é ranking.
- **Tese 138 (n = 8 fatias sob α < 2):** criada e integrada 2026-12-14 — números verificados rodando `sim_t138_n8_alfa.py` (batem com `results_t138_n8_alfa.csv`, semente fixa 138, trocas medianas 3 nas três formas, fração de dias φ<0 de 50,0%/50,0%/51,1%, identidades do n = 8 em α = 1,5/1,75 — custo pelo fator p + (1−p)/n^(α−1) em n = 4/8, casamento exato a trade = m = 10%, n = 1 qualquer p igual, p = 1 qualquer n igual — em self-check, células redundantes não simuladas), cenário 151 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas/venue (M4), γ fino (0,02/0,12), m ≠ 10% sob γ ≠ 0,08, p fino sob γ ≠ 0,08 e n = 16 fora da grade e p estilizado, hedge parcial e preço durante o TWAP não modelados (janela mais longa a n = 8 torna o marginal medido um teto), impacto como fração do NAV (capacidade T43), s* é razão de medianas e o marginal 4→8 é diferença de economias medianas, c correlacionado com |r|, rebate maker, teto entre 15% e 25%, alvo só-teto entre 4,5% e 6,75% e piso entre 0,50 e 0,75 fora da grade, sinal robusto é o marginal ~1/5 do s* de 1→4 nos dois α, a vantagem da banda acima de US$ 3 mil em todo n e o p90 imóvel — contagem de células do UT45 trocou de sinal entre as sementes 134–138, não é ranking.
- **Tese 139 (n = 16 fatias sob α < 2):** criada e integrada 2026-12-14 — números verificados rodando `sim_t139_n16_alfa.py` (batem com `results_t139_n16_alfa.csv`, semente fixa 139, trocas medianas 3 nas três formas, fração de dias φ<0 de 50,0%/50,0%/48,9%, identidades do n = 16 em α = 1,5/1,75 — custo pelo fator p + (1−p)/n^(α−1) em n = 4/8/16, casamento exato a trade = m = 10%, n = 1 qualquer p igual, p = 1 qualquer n igual — em self-check, células redundantes não simuladas), cenário 152 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas/venue (M4), γ fino (0,02/0,12), m ≠ 10% sob γ ≠ 0,08, p fino sob γ ≠ 0,08 e n = 32 fora da grade e p estilizado, hedge parcial e preço durante o TWAP não modelados (janela ainda mais longa a n = 16 torna o marginal medido um teto), impacto como fração do NAV (capacidade T43), s* é razão de medianas e o marginal 8→16 é diferença de economias medianas, c correlacionado com |r|, rebate maker, teto entre 15% e 25%, alvo só-teto entre 4,5% e 6,75% e piso entre 0,50 e 0,75 fora da grade, sinal robusto é o marginal ~1/3 do marginal de 4→8 nos dois α, a vantagem da banda acima de US$ 3 mil em todo n e o p90 imóvel — contagem de células do UT45 oscilou entre as sementes 134–139, não é ranking.
- **Tese 140 (γ fino sob α < 2):** criada e integrada 2026-12-14 — números verificados rodando `sim_t140_gamma_fino.py` (batem com `results_t140_gamma_fino.csv`, semente fixa 140, trocas medianas 3 nas três formas, fração de dias φ<0 de 48,9%/50,0%/50,0%, identidades do γ fino em α = 1,5/1,75 — custo linear em γ com razão exata γ/0,08, custo pelo fator p + (1−p)/n^(α−1), casamento exato a trade = m = 10%, n = 1 qualquer p igual, p = 1 qualquer n igual — em self-check, células redundantes não simuladas), cenário 153 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas/venue (M4), m ≠ 10% sob γ ≠ 0,08, p fino sob γ ≠ 0,08, γ abaixo de 0,02 e n = 32 fora da grade e p estilizado, hedge parcial e preço durante o TWAP não modelados (marginal medido é teto), impacto como fração do NAV (capacidade T43), s* é razão de medianas, c correlacionado com |r|, rebate maker, teto entre 15% e 25%, alvo só-teto entre 4,5% e 6,75% e piso entre 0,50 e 0,75 fora da grade, sinal robusto é a interpolação da razão s*(γ) nos dois α, a vantagem da banda acima de US$ 3 mil mesmo a γ = 0,02 e o p90 imóvel — contagem de células do UT45 oscilou entre as sementes 134–140, não é ranking.
- **Tese 141 (n = 32 fatias sob α < 2):** criada e integrada 2026-12-14 — números verificados rodando `sim_t141_n32_alfa.py` (batem com `results_t141_n32_alfa.csv`, semente fixa 141, trocas medianas 3 nas três formas, fração de dias φ<0 de 52,2%/50,0%/50,0%, identidades do n = 32 em α = 1,5/1,75 — custo pelo fator p + (1−p)/n^(α−1) em n = 4/8/16/32, casamento exato a trade = m = 10%, n = 1 qualquer p igual, p = 1 qualquer n igual — em self-check, células redundantes não simuladas), cenário 154 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas/venue (M4), m ≠ 10% sob γ ≠ 0,08, p fino sob γ ≠ 0,08, γ abaixo de 0,02 e n = 64 fora da grade e p estilizado, hedge parcial e preço durante o TWAP não modelados (janela ainda mais longa a n = 32 torna o marginal medido um teto), impacto como fração do NAV (capacidade T43), s* é razão de medianas e o marginal 16→32 é diferença de economias medianas, c correlacionado com |r|, rebate maker, teto entre 15% e 25%, alvo só-teto entre 4,5% e 6,75% e piso entre 0,50 e 0,75 fora da grade, sinal robusto é o marginal da quarta dobra na casa dos centavos nos dois α, a vantagem da banda acima de US$ 3 mil em todo n e o p90 imóvel — contagem de células do UT45 oscilou entre as sementes 134–141, não é ranking.
- **Tese 142 (interação m × γ sob α < 2):** criada e integrada 2026-12-14 — números verificados rodando `sim_t142_interacao_m_gamma.py` (batem com `results_t142_interacao_m_gamma.csv`, semente fixa 142, trocas medianas 3 nas três formas, fração de dias φ<0 de 51,1%/50,0%/50,0%, identidades da interação em α = 1,5/1,75 — custo pelo fator p + (1−p)/n^(α−1), razão de custo de cada canto contra a base igual a (γ/0,08)·(m/0,10)^(2−α) em qualquer trade, casamento exato a trade = m em cada canto, n = 1 qualquer p igual, p = 1 qualquer n igual — em self-check, células redundantes não simuladas), cenário 155 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas/venue (M4), p fino sob γ ≠ 0,08, γ abaixo de 0,02, m fino (7,5%/15%) sob γ ≠ 0,08 e n = 64 fora da grade e p estilizado, hedge parcial e preço durante o TWAP não modelados (marginal medido é teto), impacto como fração do NAV (capacidade T43), s* é razão de medianas, c correlacionado com |r|, rebate maker, teto entre 15% e 25%, alvo só-teto entre 4,5% e 6,75% e piso entre 0,50 e 0,75 fora da grade, sinal robusto é a razão dos cantos seguindo o produto previsto nos dois α, a vantagem da banda acima de US$ 3 mil em todo canto e o p90 imóvel — contagem de células do UT45 oscilou entre as sementes 134–142, não é ranking.
- **Tese 143 (p fino sob γ ≠ 0,08, interação p × γ):** criada e integrada 2026-12-14 — números verificados rodando `sim_t143_p_fino_gamma.py` (batem com `results_t143_p_fino_gamma.csv`, semente fixa 143, trocas medianas 3 nas três formas, fração de dias φ<0 de 48,9%/50,0%/48,9%, identidades da interação em α = 1,5/1,75 — custo pelo fator p + (1−p)/n^(α−1), economia fracionária (1−fator(p,n))/(1−fator(0,n)) igual a (1−p) exato em qualquer α/γ/n, razão de custo entre γ igual a γ/0,08 em qualquer trade/p, n = 1 qualquer p igual, p = 1 qualquer n igual — em self-check, células redundantes não simuladas), cenário 156 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas/venue (M4), γ abaixo de 0,02, m fino (7,5%/15%) sob γ ≠ 0,08, p fino sob m ≠ 10% e n = 64 fora da grade e p estilizado, hedge parcial e preço durante o TWAP não modelados (marginal medido é teto), impacto como fração do NAV (capacidade T43), s* é razão de medianas, c correlacionado com |r|, rebate maker, teto entre 15% e 25%, alvo só-teto entre 4,5% e 6,75% e piso entre 0,50 e 0,75 fora da grade, sinal robusto é a razão em p seguindo (1−p) nos três γ e nos dois α, a vantagem da banda acima de US$ 3,5 mil em toda combinação e o p90 imóvel — contagem de células do UT45 oscilou entre as sementes 134–143, não é ranking.
- **Tese 144 (n = 64 fatias sob α < 2):** criada e integrada 2026-12-14 — números verificados rodando `sim_t144_n64_alfa.py` (batem com `results_t144_n64_alfa.csv`, semente fixa 144, trocas medianas 3 nas três formas, fração de dias φ<0 de 48,9%/50,0%/50,0%, identidades do n = 64 em α = 1,5/1,75 — custo pelo fator p + (1−p)/n^(α−1) em n = 4/8/16/32/64, n = 1 qualquer p igual, p = 1 qualquer n igual, casamento exato a trade = m = 10% — em self-check, células redundantes não simuladas), cenário 157 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas/venue (M4), m fino (7,5%/15%) sob γ ≠ 0,08, p fino sob m ≠ 10%, γ abaixo de 0,02 e n = 128 fora da grade e p estilizado, hedge parcial e preço durante o TWAP não modelados (com n = 64 a janela é ainda mais longa — marginal medido é teto), impacto como fração do NAV (capacidade T43), s* é razão de medianas e o marginal 32→64 é diferença de economias medianas, c correlacionado com |r|, rebate maker, teto entre 15% e 25%, alvo só-teto entre 4,5% e 6,75% e piso entre 0,50 e 0,75 fora da grade, sinal robusto é o marginal de 32→64 na casa dos centavos nos dois α e nos dois p, a vantagem da banda acima de US$ 3,0 mil em toda combinação e o p90 imóvel — contagem de células do UT45 oscilou entre as sementes 134–144, não é ranking.
- **Tese 145 (γ abaixo de 0,02 sob α < 2):** criada e integrada 2026-12-14 — números verificados rodando `sim_t145_gamma_baixo.py` (batem com `results_t145_gamma_baixo.csv`, semente fixa 145, trocas medianas 3 nas três formas, fração de dias φ<0 de 49,4%/50,0%/50,0%, identidades do γ baixo em α = 1,5/1,75 — custo linear em γ com razão exata γ/0,08 inclusive 0,005/0,01, custo pelo fator p + (1−p)/n^(α−1), n = 1 qualquer p igual, p = 1 qualquer n igual, casamento exato a trade = m = 10% — em self-check, células redundantes não simuladas), cenário 158 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas/venue (M4), m fino (7,5%/15%) sob γ ≠ 0,08, p fino sob m ≠ 10%, γ abaixo de 0,005 e n = 128 fora da grade e p estilizado, hedge parcial e preço durante o TWAP não modelados (marginal medido é teto), impacto como fração do NAV (capacidade T43), s* é razão de medianas e a razão s*(γ)/s*(0,08) é mediana de razões por célula, c correlacionado com |r|, rebate maker, teto entre 15% e 25%, alvo só-teto entre 4,5% e 6,75% e piso entre 0,50 e 0,75 fora da grade, sinal robusto é a razão de s* sobre a reta γ/0,08 nos dois pontos novos e nos dois α, a vantagem da banda acima de US$ 2,7 mil em toda combinação e o p90 imóvel — contagem de células do UT45 oscilou entre as sementes 134–145, não é ranking.
- **Tese 146 (p fino sob m ≠ 10%, interação p × m):** criada e integrada 2026-12-15 — números verificados rodando `sim_t146_p_fino_m.py` (batem com `results_t146_p_fino_m.csv`, semente fixa 146, trocas medianas 3 nas três formas, fração de dias φ<0 de 50,0% nas três formas, identidades da interação em α = 1,5/1,75 — custo pelo fator p + (1−p)/n^(α−1), economia fracionária (1−fator(p,n))/(1−fator(0,n)) igual a (1−p) exato em qualquer α/m/n, razão de custo entre m igual a (m/0,10)^(2−α) em qualquer trade/p, n = 1 qualquer p igual, p = 1 qualquer n igual — em self-check, células redundantes não simuladas), cenário 159 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas/venue (M4), m fino (7,5%/15%) sob γ ≠ 0,08, γ abaixo de 0,005 e n = 128 fora da grade e p estilizado, hedge parcial e preço durante o TWAP não modelados (marginal medido é teto), impacto como fração do NAV (capacidade T43), s* é razão de medianas e a razão s*(p)/s*(0) é mediana de razões por célula, c correlacionado com |r|, rebate maker, teto entre 15% e 25%, alvo só-teto entre 4,5% e 6,75% e piso entre 0,50 e 0,75 fora da grade, sinal robusto é a razão em p seguindo (1−p) nos três m e nos dois α, a vantagem da banda acima de US$ 3,6 mil em toda combinação e o p90 imóvel — contagem de células do UT45 oscilou entre as sementes 134–146, não é ranking.
- **Tese 147 (γ muito baixo, abaixo de 0,005, sob α < 2):** criada e integrada 2026-12-15 — números verificados rodando `sim_t147_gamma_muito_baixo.py` (batem com `results_t147_gamma_muito_baixo.csv`, semente fixa 147, trocas medianas 3 nas três formas, fração de dias φ<0 de 48,9%/50,0%/50,0%, identidades do γ muito baixo em α = 1,5/1,75 — custo linear em γ com razão exata γ/0,08 inclusive 0,001/0,002, custo pelo fator p + (1−p)/n^(α−1), economia fracionária (1−p) exata, n = 1 qualquer p igual, p = 1 qualquer n igual, casamento exato a trade = m = 10% — em self-check, células redundantes não simuladas), cenário 160 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas/venue (M4), m fino (7,5%/15%) sob γ ≠ 0,08, γ = 0 exato e n = 128 fora da grade e p estilizado, hedge parcial e preço durante o TWAP não modelados (marginal medido é teto), impacto como fração do NAV (capacidade T43), s* é razão de medianas e a razão s*(γ)/s*(0,08) é mediana de razões por célula — a γ ≤ 0,005 a economia absoluta é de dezenas de dólares e a razão fica ~20% abaixo da reta, leitura limitada pelo ruído —, c correlacionado com |r|, rebate maker, teto entre 15% e 25%, alvo só-teto entre 4,5% e 6,75% e piso entre 0,50 e 0,75 fora da grade, sinal robusto é o s* em centavos a γ ≤ 0,002, a vantagem da banda acima de US$ 3,0 mil em toda combinação e o p90 imóvel — contagem de células do UT45 oscilou entre as sementes 134–147, não é ranking.
- **Tese 148 (m fino 7,5%/15% sob γ ≠ 0,08, α < 2):** criada e integrada 2026-12-15 — números verificados rodando `sim_t148_m_fino_gamma.py` (batem com `results_t148_m_fino_gamma.csv`, semente fixa 148, trocas medianas 3 nas três formas, fração de dias φ<0 de 50,0%/50,0%/50,0%, identidades do m fino em α = 1,5/1,75 — razão de custo entre m igual a (m/0,10)^(2−α) inclusive 7,5%/15% em qualquer γ, razão entre γ igual a γ/0,08, custo pelo fator p + (1−p)/n^(α−1), economia fracionária (1−p) exata, n = 1 qualquer p igual, p = 1 qualquer n igual, casamento exato a trade = m — em self-check, células redundantes não simuladas), cenário 161 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas/venue (M4), γ = 0 exato, n = 128 e m entre 7,5% e 15% fora dos pontos medidos fora da grade e p estilizado, hedge parcial e preço durante o TWAP não modelados (marginal medido é teto), impacto como fração do NAV (capacidade T43), s* é razão de medianas e a razão s*(m)/s*(10%) é mediana de razões por célula — a γ = 0,01 as razões por célula variam muito, leitura limitada pelo ruído —, c correlacionado com |r|, rebate maker, teto entre 15% e 25%, alvo só-teto entre 4,5% e 6,75% e piso entre 0,50 e 0,75 fora da grade, sinal robusto é a razão interior perto do previsto nos dois γ, a vantagem da banda acima de US$ 3,2 mil em toda combinação e o p90 imóvel — contagem de células do UT45 oscilou entre as sementes 134–148, não é ranking.
- **Tese 149 (γ = 0 exato, α < 2):** criada e integrada 2026-12-15 — números verificados rodando `sim_t149_gamma_zero.py` (batem com `results_t149_gamma_zero.csv`, semente fixa 149, trocas medianas 3 nas três formas, fração de dias φ<0 de 51,1%/50,0%/50,0%, identidades em α = 1,5/1,75 — impacto identicamente zero a γ = 0 em qualquer α/trade/p/n, razão entre γ igual a γ/0,08, custo pelo fator p + (1−p)/n^(α−1), economia fracionária (1−p) exata a γ > 0, n = 1 qualquer p igual, p = 1 qualquer n igual, casamento exato a trade = m — em self-check, células redundantes não simuladas), cenário 162 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas/venue (M4), γ = 0 é limite idealizado (venue real tem impacto/spread além do c linear; spread fixo entraria como s > 0 e reforçaria n = 1), n = 128, c correlacionado com |r|, rebate maker, teto entre 15% e 25%, alvo só-teto entre 4,5% e 6,75% e piso entre 0,50 e 0,75 fora da grade, a invariância a γ = 0 é identidade algébrica do modelo — o conteúdo medido é a vantagem da banda sem impacto e o UT45/teto nesse limite —, sinal robusto é s* = 0 exato, a vantagem da banda acima de US$ 1,2 mil sem impacto e o p90 imóvel — contagem de células do UT45 oscilou entre as sementes 134–149, não é ranking.
- **Tese 150 (n = 128 fatias, α < 2):** criada e integrada 2026-12-15 — números verificados rodando `sim_t150_n128_alfa.py` (batem com `results_t150_n128_alfa.csv`, semente fixa 150, trocas medianas 3 nas três formas, fração de dias φ<0 de 50,0%/50,0%/50,0%, identidades em α = 1,5/1,75 — custo pelo fator p + (1−p)/n^(α−1) em n = 4/8/16/32/64/128, n = 1 qualquer p igual, p = 1 qualquer n igual, casamento exato a trade = m — em self-check, células redundantes não simuladas), cenário 163 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas/venue (M4), c correlacionado com |r|, rebate maker, teto entre 15% e 25%, alvo só-teto entre 4,5% e 6,75% e piso entre 0,50 e 0,75 fora da grade, hedge parcial e movimento de preço durante o TWAP não modelados (marginal medido é teto, não piso), s* é razão de medianas e o marginal 64→128 é diferença de economias medianas — sinal robusto é o marginal de 64→128 na casa dos centavos nos dois α e nos dois p, a vantagem da banda acima de US$ 3,2 mil em toda combinação e o p90 imóvel — contagem de células do UT45 oscilou entre as sementes 134–150, não é ranking.
- **Tese 151 (rebate maker, c < 0, α < 2):** criada e integrada 2026-12-15 — números verificados rodando `sim_t151_rebate_maker.py` (batem com `results_t151_rebate_maker.csv`, semente fixa 151, trocas medianas 3 nas três formas, fração de dias φ<0 de 49,4%/50,0%/48,9%, identidades em α = 1,5/1,75 — rebate exato −c·giro no salto único a c = −5/0/+10 bps com giro idêntico, custo pelo fator p + (1−p)/n^(α−1), n = 1 qualquer p igual, p = 1 qualquer n igual, casamento exato a trade = m — em self-check, células redundantes não simuladas; primeira execução com c em 5 pontos estourou timeout de 25 min sob carga dos outros loops e a grade foi reduzida a c ∈ {−5; 0; 10} bps), cenário 164 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas/venue (M4), c correlacionado com |r| e seleção adversa/não-preenchimento maker não modelados (ganho do rebate é teto, não piso), teto entre 15% e 25%, alvo só-teto entre 4,5% e 6,75% e piso entre 0,50 e 0,75 fora da grade, hedge parcial e movimento de preço durante o TWAP não modelados, s* é razão de medianas e o rebate de equilíbrio é extrapolação linear da inclinação entre −5 e +10 bps — sinal robusto é a vantagem da banda acima de US$ 1,6 mil mesmo a c = −5, a inclinação de ~US$ 19–28/bp e o p90 imóvel — contagem de células do UT45 oscilou entre as sementes 134–151, não é ranking.
- **Tese 152 (c taker alto 25/50 bps, α < 2):** criada e integrada 2026-12-15 — números verificados rodando `sim_t152_c_taker_alto.py` (batem com `results_t152_c_taker_alto.csv`, semente fixa 152, trocas medianas 3 nas três formas, fração de dias φ<0 de 47,8%/50,0%/50,0%, identidades em α = 1,5/1,75 — termo exato −c·giro no salto único a c = 10/25/50 bps com giro idêntico, custo pelo fator p + (1−p)/n^(α−1), n = 1 qualquer p igual, p = 1 qualquer n igual, casamento exato a trade = m — em self-check, células redundantes não simuladas), cenário 165 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas/venue (M4), c correlacionado com |r| não modelado (spread em estresse torna US$ 639 piso, não teto, para venue cara), teto entre 15% e 25%, alvo só-teto entre 4,5% e 6,75% e piso entre 0,50 e 0,75 fora da grade, hedge parcial e movimento de preço durante o TWAP não modelados, s* é razão de medianas — sinal robusto é a vantagem da banda acima de US$ 3,1 mil mesmo a c = 50, a inclinação de ~US$ 25/bp igual nos dois trechos e o p90 imóvel — contagem de células do UT45 oscilou entre as sementes 134–152, não é ranking.
- **Tese 153 (c correlacionado com |r|, α < 2):** criada e integrada 2026-12-15 — números verificados rodando `sim_t153_c_estresse.py` (batem com `results_t153_c_estresse.csv`, semente fixa 153, identidades em α = 1,5/1,75 — média incondicional de c_t = c̄ nos dois w > 0, w = 0 idêntico ao c fixo, termo exato c̄·|r|/E|r| no salto +10% com LIN w = 1, custo pelo fator p + (1−p)/n^(α−1), n = 1 qualquer p igual — em self-check, células redundantes não simuladas), cenário 166 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas/venue (M4), c correlacionado com desvio acumulado/regime/tamanho do trade não modelado, teto entre 15% e 25%, alvo só-teto entre 4,5% e 6,75% e piso entre 0,50 e 0,75 fora da grade, hedge parcial e movimento de preço durante o TWAP não modelados, s* é razão de medianas — sinal robusto é o ganho pareado QUAD positivo nas 72 células e a vantagem acima de US$ 3,9 mil nos três c — contagem de células do UT45 oscilou entre as sementes 134–153, não é ranking.
- **Tese 154 (c em estresse w = 0,5, α < 2):** criada e integrada 2026-12-15 — números verificados rodando `sim_t154_c_estresse_w50.py` (batem com `results_t154_c_estresse_w50.csv`, semente fixa 154, identidades em α = 1,5/1,75 — média incondicional de c_t = c̄ a w = 0,5, w = 0 idêntico ao c fixo, termo exato c̄·(0,5 + 0,5·|r|/E|r|) no salto +10% LIN, custo pelo fator p + (1−p)/n^(α−1), n = 1 qualquer p igual — em self-check, células redundantes não simuladas), cenário 167 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas/venue (M4), w entre 0,5 e 1 na mesma semente e c correlacionado com desvio acumulado/regime/tamanho do trade não modelados, teto entre 15% e 25%, alvo só-teto entre 4,5% e 6,75% e piso entre 0,50 e 0,75 fora da grade, hedge parcial e movimento de preço durante o TWAP não modelados, s* é razão de medianas — sinal robusto é a vantagem acima de US$ 3,8 mil nos três c e a perda da âncora ~metade da de w = 1 — contagem de células do UT45 oscilou entre as sementes 134–154, não é ranking.
- **Tese 155 (curva em w do c em estresse na mesma semente, α < 2):** criada e integrada 2026-12-15 — números verificados rodando `sim_t155_c_estresse_curva_w.py` (batem com `results_t155_c_estresse_curva_w.csv`, semente fixa 155, 24.917 linhas, identidades em α = 1,5/1,75 — média incondicional de c_t = c̄ a w ∈ {0,5; 1}, w = 0 idêntico ao c fixo, termo exato c̄·(0,5 + 0,5·|r|/E|r|) no salto +10% LIN w = 0,5, custo pelo fator p + (1−p)/n^(α−1), n = 1 qualquer p igual — em self-check, células redundantes não simuladas), cenário 168 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas/venue (M4), w = 0,25/0,75 e c correlacionado com desvio acumulado/regime/tamanho do trade não modelados, teto entre 15% e 25%, alvo só-teto entre 4,5% e 6,75% e piso entre 0,50 e 0,75 fora da grade, hedge parcial e movimento de preço durante o TWAP não modelados, s* é razão de medianas — sinal robusto é a vantagem acima de US$ 4,0 mil nos cinco c e a razão ganho(0,5)/ganho(1) de 0,56–0,61 — contagem de células do UT45 oscilou entre as sementes 134–155, não é ranking.
- **Tese 156 (w nos quartos do c em estresse na mesma semente, α < 2):** criada e integrada 2026-12-15 — números verificados rodando `sim_t156_c_estresse_w_quartos.py` (batem com `results_t156_c_estresse_w_quartos.csv`, semente fixa 156, 44.693 linhas, identidades em α = 1,5/1,75 — média incondicional de c_t = c̄ a w ∈ {0,25; 0,5; 0,75; 1} LIN/QUAD, w = 0 idêntico ao c fixo, termo exato c̄·(0,5 + 0,5·|r|/E|r|) no salto +10% LIN w = 0,5, custo pelo fator p + (1−p)/n^(α−1), n = 1 qualquer p igual — em self-check, células redundantes não simuladas), cenário 169 cruza os mesmos números. Ressalvas: caminhos sintéticos AR(1) sem série real (M9), grade não é cotação de keeper/gas/venue (M4), c correlacionado com desvio acumulado/regime/tamanho do trade não modelados, teto entre 15% e 25%, alvo só-teto entre 4,5% e 6,75% e piso entre 0,50 e 0,75 fora da grade, hedge parcial e movimento de preço durante o TWAP não modelados, s* é razão de medianas — sinal robusto é a vantagem acima de US$ 3,6 mil nos nove c e as razões ganho(w)/ganho(1) perto da reta — contagem de células do UT45 oscilou entre as sementes 134–156, não é ranking.
