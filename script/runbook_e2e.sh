#!/usr/bin/env bash
# Executable end-to-end runbook flow for BTCDOWN V2 (adopted design:
# USDC collateral, 1x short, weekly batching) against the EMULATED
# venue on a fresh local anvil. No mainnet, no testnet, no real money:
# DeployV2 reverts off local chains, and this script only talks to the
# anvil it starts. This is the flow docs/RUNBOOK_V2.md describes,
# made runnable so the AI human-use pass executes instructions instead
# of improvising them.
#
# Flow: deploy -> mint mock USDC -> queue deposit 90,000 -> advance one
# epoch -> settle -> claim DOWN -> BTC halves (operator moves oracle +
# venue mark) -> NAV/DOWN price must show the fall profit net of fees
# -> queue full redemption -> advance one epoch -> settle -> claim ->
# mock USDC back must exceed the deposit by roughly the fall gain.
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$HOME/.foundry/bin:$PATH"

# Preflight with plain-language errors: a first-time runner who skipped
# a quickstart step should be told exactly what is missing, not handed
# a raw forge/cast failure halfway through.
for tool in forge cast anvil; do
  command -v "$tool" >/dev/null 2>&1 || {
    echo "FAIL: '$tool' not found. Install Foundry first:" >&2
    echo '  curl -L https://foundry.paradigm.xyz | bash && foundryup' >&2
    echo '  export PATH="$HOME/.foundry/bin:$PATH"' >&2
    exit 1
  }
done
if [ ! -d lib/openzeppelin-contracts ] || [ ! -d lib/forge-std ]; then
  echo "FAIL: dependencies missing in lib/. Install them first:" >&2
  echo "  forge install --no-git --shallow OpenZeppelin/openzeppelin-contracts@v5.0.2 foundry-rs/forge-std@v1.9.4" >&2
  exit 1
fi

PORT="${RUNBOOK_PORT:-18545}"
RPC="http://127.0.0.1:${PORT}"
# Anvil's well-known public dev account 0 (never a real key).
KEY="0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80"
USER="0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266"

anvil --port "$PORT" --silent &
ANVIL_PID=$!
trap 'kill "$ANVIL_PID" 2>/dev/null || true' EXIT
for _ in $(seq 1 50); do
  cast block-number --rpc-url "$RPC" >/dev/null 2>&1 && break
  sleep 0.2
done
cast block-number --rpc-url "$RPC" >/dev/null 2>&1 || {
  echo "FAIL: anvil did not start on port $PORT (already in use?)." >&2
  echo "Retry with a free port: RUNBOOK_PORT=18546 bash script/runbook_e2e.sh" >&2
  exit 1
}

DEPLOY_OUT="$(forge script script/DeployV2.s.sol --rpc-url "$RPC" \
  --broadcast --non-interactive --private-key "$KEY" 2>&1)"
addr() { echo "$DEPLOY_OUT" | grep -E "$1" | grep -oE '0x[0-9a-fA-F]{40}' | head -1; }
COLLATERAL="$(addr 'Collateral \(6 dec\):')"
DOWN="$(addr '^  DOWN:')"
VAULT="$(addr 'Vault V2')"
ADAPTER="$(addr 'Emulated adapter:')"
BTC_ORACLE="$(addr 'BTC oracle:')"
Q_ORACLE="$(addr 'Collateral oracle:')"
for a in "$COLLATERAL" "$DOWN" "$VAULT" "$ADAPTER" "$BTC_ORACLE" "$Q_ORACLE"; do
  [ -n "$a" ] || { echo "FAIL: could not parse deploy output"; echo "$DEPLOY_OUT"; exit 1; }
done
echo "deployed vault=$VAULT down=$DOWN collateral=$COLLATERAL adapter=$ADAPTER"

send() { cast send --rpc-url "$RPC" --private-key "$KEY" "$@" >/dev/null; }
call() { cast call --rpc-url "$RPC" "$@" | awk '{print $1}'; }
advance_epoch() { # 7 days + 1h, then refresh oracle/mark freshness
  cast rpc --rpc-url "$RPC" evm_increaseTime 608400 >/dev/null
  cast rpc --rpc-url "$RPC" evm_mine >/dev/null
}

# Bootstrap: deposit 90,000 mock USDC into epoch 0.
send "$COLLATERAL" "mint(address,uint256)" "$USER" 90000000000
send "$COLLATERAL" "approve(address,uint256)" "$VAULT" 90000000000
send "$VAULT" "queueDeposit(uint256)" 90000000000
advance_epoch
send "$BTC_ORACLE" "setPrice(uint256)" 9000000000000        # $90,000, fresh
send "$ADAPTER" "setMarkPrice(uint256)" 9000000000000
send "$Q_ORACLE" "setPrice(uint256)" 100000000
send "$VAULT" "settleEpoch(uint256)" 0
send "$VAULT" "claim(uint256)" 0
DOWN_BAL="$(call "$DOWN" "balanceOf(address)(uint256)" "$USER")"
echo "after bootstrap: DOWN balance (1e18) = $DOWN_BAL"
# 90,000 at $100 less 0.10% fee = 899.1 DOWN.
[ "$DOWN_BAL" = "899100000000000000000" ] || { echo "FAIL: expected 899.1 DOWN"; exit 1; }

# BTC halves: operator (deployer) moves oracle + emulated venue mark.
send "$BTC_ORACLE" "setPrice(uint256)" 4500000000000        # $45,000
send "$ADAPTER" "setMarkPrice(uint256)" 4500000000000
NAV="$(call "$VAULT" "navUsd()(int256)")"
PRICE="$(call "$VAULT" "downPriceUsd()(uint256)")"
echo "after BTC -50%: NAV (1e18 USD) = $NAV, DOWN price (1e18) = $PRICE"
python3 - "$NAV" "$PRICE" <<'PY'
import sys
nav, price = int(sys.argv[1]) / 1e18, int(sys.argv[2]) / 1e18
assert 130_000 < nav < 140_000, f"NAV {nav} not ~135k after halving"
assert 145 < price < 155, f"DOWN price {price} not ~150 after halving"
print(f"fall profit check OK: NAV ${nav:,.2f}, DOWN ${price:,.2f}")
PY

# Full redemption in the next weekly batch; profit must pay out in full.
send "$DOWN" "approve(address,uint256)" "$VAULT" "$DOWN_BAL"
send "$VAULT" "queueRedemption(uint256)" "$DOWN_BAL"
advance_epoch
send "$BTC_ORACLE" "setPrice(uint256)" 4500000000000
send "$ADAPTER" "setMarkPrice(uint256)" 4500000000000
send "$Q_ORACLE" "setPrice(uint256)" 100000000
send "$VAULT" "settleEpoch(uint256)" 1
send "$VAULT" "claim(uint256)" 1
USDC_BAL="$(call "$COLLATERAL" "balanceOf(address)(uint256)" "$USER")"
echo "after full redemption: mock USDC (6 dec) = $USDC_BAL"
python3 - "$USDC_BAL" <<'PY'
import sys
bal = int(sys.argv[1]) / 1e6
assert 130_000 < bal < 140_000, f"payout {bal} not ~135k (deposit was 90k)"
print(f"redemption check OK: paid {bal:,.2f} mock USDC on a 90,000 deposit")
PY
echo "RUNBOOK E2E OK"
