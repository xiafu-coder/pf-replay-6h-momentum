"""Entry for the bounty u-bryanphan-pump-fun-6h-free-paper-replay-top-c7a42750.

A deterministic, stdlib-only paper-trading bot on the vendored agent-fun/replay/v2 shim
(vendor/makefun_bot.py): it buys each new pump.fun coin once at min(0.05 SOL, the coin's
size cap) and takes profit when a holding's reserve-implied price reaches twice its entry
price, selling the whole position. Every open position's entry price lives only in memory,
keyed by mint and captured from the live curve state the shim keeps current — never from a
file — so a restart simply re-derives what the live account and curves still report.
"""

import os
import sys

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))

import makefun_bot  # noqa: E402  (after the sys.path line: -P leaves the script directory off sys.path)

STAKE_LAMPORTS = makefun_bot.LAMPORTS_PER_SOL // 20
MIN_BUY_LAMPORTS = makefun_bot.LAMPORTS_PER_SOL // 200
MAX_SLIPPAGE_BPS = 10_000

# Coins announced by a CreateEvent and not yet bought or skipped (membership tests only).
candidates = set()
# mint -> (virtual_quote, virtual_token) of the curve when the buy was decided: the
# quote-reserve-implied entry price, kept as two ints so comparisons stay exact.
entry_prices = {}


def _doubled(entry, curve):
    """True when the curve's reserve-implied price is at least twice the entry price."""
    vq0, vt0 = entry
    vq, vt = curve.virtual_quote_reserves, curve.virtual_token_reserves
    if vt0 <= 0 or vt <= 0:
        return False
    return vq * vt0 >= 2 * vq0 * vt


def on_batch(state, batch):
    caps = state.hello["caps"]
    max_open = caps["max_open_positions"]
    tx = state.tx_fee_lamports()
    free = state.free_cash_lamports()
    slots = max_open - state.committed_position_count()
    orders = []

    # Take profit first: flatten any holding whose curve has doubled since entry.
    for mint, holding in list(state.positions.items()):
        curve = state.curves.get(mint)
        entry = entry_prices.get(mint)
        if curve is None or entry is None or not _doubled(entry, curve):
            continue
        if len(orders) >= caps["max_orders_per_batch"]:
            break
        orders.append(
            {"side": "sell", "mint": mint, "token_amount": holding.token_amount, "max_slippage_bps": MAX_SLIPPAGE_BPS}
        )
        entry_prices.pop(mint, None)

    # Entries: one buy per coin, sized min(0.05 SOL, the coin's size cap), on the first
    # batch whose cap lets it buy a meaningful amount.
    for e in batch["events"]:
        mint = e["mint"]
        if e["event"] == "CreateEvent":
            candidates.add(mint)
        if mint not in candidates:
            continue
        curve = state.curves.get(mint)
        if curve is None or curve.complete:
            candidates.discard(mint)
            continue
        cap = state.max_buy_lamports(mint)
        if cap < MIN_BUY_LAMPORTS:
            continue
        candidates.discard(mint)
        amount = min(cap, STAKE_LAMPORTS)
        if len(orders) >= caps["max_orders_per_batch"] or slots <= 0 or slots > max_open or free < amount + tx:
            continue
        orders.append({"side": "buy", "mint": mint, "quote_lamports": amount, "max_slippage_bps": MAX_SLIPPAGE_BPS})
        entry_prices[mint] = (curve.virtual_quote_reserves, curve.virtual_token_reserves)
        free -= amount + tx
        slots -= 1
    return orders


if __name__ == "__main__":
    makefun_bot.run(on_batch)
