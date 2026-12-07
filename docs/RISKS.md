# Riscos — BTCDOWN Inverse

Leia antes de qualquer uso. Este projeto é um MVP educacional, não auditado,
e não deve receber dinheiro real.

## 1. Liquidação por alta do BTC

O DOWN perde quando o BTC sobe, por desenho. Se o BTC subir 100% num só
período sem rebalanceamento, o NAV vai a zero e o DOWN vale zero. O
rebalanceamento diário reduz esse risco para a alta de um dia, mas não o
elimina: uma alta de 60% ao dia por 2 dias corta 84% do NAV (simulação,
cenário 5: NAV de US$ 90.000 para US$ 14.400). Não existe proteção contra
alta forte e rápida além do rebalanceamento frequente e da liquidação
parcial prevista. Depois que o NAV zera, o vault é terminal: novos
depósitos revertem com erro explícito (`NavZero`, ver `BTCDownVault.sol`)
e o DOWN não volta a valer nada — só um vault novo reinicia o token.

## 2. Decay de volatilidade

Em mercado lateral e volátil o DOWN perde mesmo com o BTC terminando no
mesmo preço: -8,77% em 10 dias no cenário simulado de oscilação de 10%.
Quem segura DOWN por semanas em mercado sem direção perde valor. O token é
uma aposta direcional de curto prazo, não uma reserva de valor.

## 3. Funding negativo

Se o funding do perp ficar negativo por muito tempo, o short paga funding
todo dia e o NAV é corroído mesmo com o BTC parado ou caindo pouco. O
funding é liquidado em wBTC e repassado ao NAV em toda operação do vault
(`settleFunding`, dentro de `_settle`); o pendente zera na liquidação,
para não ser contado duas vezes.

## 4. Oráculo

Preço errado ou obsoleto gera mint e resgate com preço errado. Mitigações
no desenho: rejeitar preço com mais de 1 hora em qualquer fonte e reverter
se as duas fontes (Chainlink e Pyth) divergirem mais de 1%. Não há TWAP nem
média de preço: o vault usa o preço spot da fonte primária, então um preço
spot manipulado, mas fresco e dentro de 1% de concordância entre as fontes,
ainda passa — a proteção é contra divergência e obsolescência, não contra
manipulação de preço spot em si (ver "Decisões adiadas" em
`docs/ARCHITECTURE.md`).
Um ataque ao oráculo ou uma falha da Chainlink/Pyth afeta diretamente o NAV.

## 5. Contraparte da perp

O short vive numa perp descentralizada (GMX v2 ou Hyperliquid no desenho).
Riscos: falha de execução da ordem, liquidação do short por gap de preço,
insolvência ou pausa da plataforma, divergência entre o preço de marcação
da perp e o do oráculo. O adapter real ainda é um stub — este é o maior
TODO do projeto.

## 6. Custódia do wBTC

O lastro é wBTC (ou tBTC). wBTC depende de custodiante (BitGo) e pode
descolar do BTC. tBTC reduz a custódia, mas tem seus próprios riscos de
ponte e de contrato. O vault não controla esse risco.

## 7. Smart contract

Contratos não auditados, com owner centralizado no MVP (pausa, taxas,
rebalanceamento e seguro dependem de uma chave). Bugs em `deposit`,
`redeem` ou `rebalance` podem travar fundos ou permitir mint incorreto.
A contabilidade de NAV foi desenhada para liquidar o PnL antes de cada
mint e resgate, mas isso não substitui auditoria e testes em fork.

## 8. Liquidez e resgate

Se o vault não tiver wBTC suficiente para um resgate grande (por exemplo,
após o short consumir margem), o resgate pode falhar ou sair com preço
pior. O fundo de seguro em BTC existe para cobrir gaps, mas é limitado e
não garante cobertura total.

## 9. Regulatório

Token inverso alavancado pode ser tratado como valor mobiliário ou
derivativo em várias jurisdições. Este projeto não oferece aconselhamento
jurídico e não deve ser ofertado ao público sem análise legal.

## Resumo

O DOWN pode ir a zero. Não coloque dinheiro que você não pode perder —
e, neste estágio, não coloque dinheiro nenhum: é um esqueleto educacional.
