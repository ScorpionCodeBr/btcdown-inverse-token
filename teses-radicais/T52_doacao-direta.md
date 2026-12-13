# Tese 52 — Transferência direta ao vault: doação, engano e o ataque que não paga

> Tese radical, 2026-12-12. Não é decisão tomada. Números de
> `simulation/sim_t52_doacao_direta.py` (stdlib only, self-checks
> passam) e `results_t52_doacao_direta.csv`; cenário 65 da simulação
> principal cruza os mesmos números. A contabilidade modelada é a do
> contrato (`contracts/BTCDownVault.sol`), não uma grade.

## A premissa questionada

Todo vault estilo ERC-4626 teme o ataque de inflação do primeiro
depositante (depositar poeira, doar muito direto ao contrato,
inflar o preço da cota, capturar o próximo depósito no
arredondamento). E todo usuário pode, por engano, fazer uma
transferência ERC-20 comum de wBTC para o endereço do vault
esperando mint. Nenhuma tese precificou o que uma transferência
direta (sem chamar `deposit()`) faz aqui — e não há função de
resgate (`rescue`) no contrato.

A resposta depende de um detalhe de contabilidade: com o short
aberto, o NAV **não** é calculado pelo saldo —
`currentNavUsd() = storedNavUsd · (2·P0 − P)/P0`, e mint/resgate
precificam por `storedNavUsd/supply`. O saldo de wBTC só entra no
NAV em dois momentos: short fechado (`emergencyCloseAndPause`,
NAV = saldo − seguro) e o sweep do resgate total para o fundo de
seguro. A doação, portanto, muda de dono conforme o estado do
vault — e em nenhum estado ela volta sozinha para quem enviou.

## Números (BTC US$ 90.000, taxas 0,10% mint/resgate)

| Caso | Preço DOWN | Novo depósito 1 BTC | Doador líquido | Seguro final |
|---|---:|---:|---:|---:|
| A. Ataque inflação, short aberto (dep. 0,001 + doa 10 BTC) | US$ 100,10 | 898,2009 DOWN | −10,0000 BTC | 10,0010 BTC |
| B. Mesmo ataque, NAV por saldo (contrafactual ERC-4626) | US$ 1.001.101,10 | 0,0898 DOWN | −0,0091 BTC | 0,0010 BTC |
| C. Transferência enganada, operação normal (doa 1 BTC) | US$ 100,10 | 0 DOWN p/ quem enviou | −1,0000 BTC | 1,0010 BTC |
| D. Doação antes do 1º depósito (1 BTC) | US$ 100,00 | 899,1000 DOWN | −1,0000 BTC | 1,0010 BTC |
| E. Doação pós-`emergencyClose` (short fechado, 1 BTC) | US$ 200,20 | 449,1005 DOWN | −1,0000 BTC | 0,0010 BTC |
| F. Doação a vault terminal, NAV zero (1 BTC) | US$ 0,00 | resgate/depósito revertem | −1,0000 BTC | 1,0000 BTC |
| G. Doação como buffer, salto +150% (1 BTC) | US$ 0,00 | — | −1,0000 BTC | 0,8000 BTC |

Sensibilidade (H): doar 0,1/1/10/100 BTC com short aberto não move
o preço (US$ 100,10) nem o mint da vítima (898,2009 DOWN) em nenhum
tamanho — a imunidade é estrutural, não calibrada.

## Leitura

1. **O ataque de inflação não paga — por dois motivos independentes.**
   Com short aberto (A), a doação nem entra no preço: o atacante
   perde os 10 BTC inteiros para o fundo de seguro no sweep, e a
   vítima minta normal. Mesmo no contrafactual por saldo (B), o
   DOWN de 18 decimais mata a perna do arredondamento: a vítima
   recebe 0,0898 DOWN (não zero), o atacante recupera 9,9919 BTC e
   perde 0,0091 BTC de taxas, e a vítima ainda captura 1,0081 BTC
   pro-rata da doação. O que a contabilidade `storedNav` muda não é
   se o ataque paga — é **quem captura a doação**: seguro (A/C/D),
   holders pro-rata (B, e E no contrato real).
2. **O risco real é o engano, não o ataque.** Transferência direta
   em operação normal (C) não minta nada, não move o preço e não
   tem caminho de volta automático: o valor fica invisível na
   contabilidade até o resgate total varrer 1,0010 BTC para o
   seguro. A única volta é discricionária — o owner chamar
   `withdrawInsurance` depois do sweep e devolver na mão. Antes do
   sweep, nem isso: `withdrawInsurance` é limitado à contabilidade
   do seguro, que não inclui a doação.
3. **O estado do vault decide o destino.** Pós-`emergencyClose`
   (E), o NAV vira por saldo e a doação dobra o preço
   (US$ 100,10 → US$ 200,20): quem segura DOWN captura, quem
   deposita depois minta metade (449,1005 vs 899,1000 DOWN). É o
   único estado em que doar é um subsídio aos incumbentes — e em
   que um depósito grande logo após o fechamento entra a preço
   inflado por qualquer saldo avulso.
4. **Doação não ressuscita nem protege holder.** Vault terminal
   (F): NAV continua zero, depósito reverte `NavZero`, resgate
   reverte por saída zero; a doação só aparece como saldo que o
   `_settle` reconcilia para a contabilidade do seguro (owner pode
   devolver). Salto +150% (G): holders zeram com ou sem doação; o
   1 BTC doado cobre o shortfall de 0,2 BTC que o saldo não cobria
   e sobram 0,8 BTC de seguro — a doação subsidia a venue/seguro,
   nunca o holder.

## Trade-off e recomendação (sem decidir)

A contabilidade `storedNav` já resolve o ataque; o que falta é
política para o engano. Opções: (i) documentar "transferência
direta = doação ao seguro" no whitepaper/README e na interface de
depósito, sem código novo; (ii) função de resgate limitada ao
excesso de saldo sobre NAV+seguro, com timelock e só para o
remetente comprovado — poder novo do owner, superfície nova;
(iii) sweep periódico do excesso para o seguro com evento, para a
doação pelo menos ficar visível e devolvível via
`withdrawInsurance` sem esperar o resgate total. Recomendação:
(i) + (iii) — visibilidade sem poder novo de saque arbitrário;
(ii) só se houver demanda real. Decidir junto com o pacote §10 e
a T42 (quem captura resíduo em impairment). Nenhuma mudança de
contrato nesta rodada.
