"""Smoke tests for main.py against the vendored shim's BotState (stdlib only)."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import main  # noqa: E402  (puts vendor/ on sys.path)
import makefun_bot  # noqa: E402

SOL = makefun_bot.LAMPORTS_PER_SOL
MINT = (key := lambda label: (label + "x" * 44)[:44])("Mint")


def hello():
    return {
        "type": "hello",
        "protocol": makefun_bot.PROTOCOL,
        "seed": "42",
        "universe": {"program": makefun_bot.PUMP_PROGRAM_ID, "quote": "SOL"},
        "capital": {"lamports": str(10 * SOL)},
        "caps": {
            "max_open_positions": 5,
            "max_order_bps_of_real_reserve": 100,
            "max_orders_per_batch": 16,
            "shorts": False,
            "leverage": False,
        },
        "latency_slots": 2,
        "fees": {
            "protocol_bps_fallback": 95,
            "creator_bps_fallback": 30,
            "base_fee_lamports": "5000",
            "priority_fee_lamports": "100000",
            "failed_tx_bps": 200,
        },
    }


def batch(seq, slot, events=(), acct=None):
    return {
        "type": "batch",
        "seq": seq,
        "slot": slot,
        "events": list(events),
        "marks": [],
        "fills": [],
        "account": acct or {"cash_lamports": str(10 * SOL), "positions": []},
    }


def create(mint, slot):
    return {
        "event": "CreateEvent",
        "mint": mint,
        "slot": slot,
        "virtual_token_reserves": str(1_073_000_000_000_000),
        "virtual_quote_reserves": str(30_000_000_000),
        "real_token_reserves": str(793_100_000_000_000),
    }


def trade(mint, slot, real_quote, vq0=30_000_000_000, vt0=1_073_000_000_000_000):
    vq = vq0 + real_quote
    vt = vq0 * vt0 // vq
    return {
        "event": "TradeEvent",
        "mint": mint,
        "slot": slot,
        "virtual_token_reserves": str(vt),
        "virtual_quote_reserves": str(vq),
        "real_token_reserves": str(vt - (vt0 - 793_100_000_000_000)),
        "real_quote_reserves": str(real_quote),
    }


def drive(events, acct=None, seq=0):
    state = makefun_bot.BotState(hello())
    b = batch(seq, 100 + seq, events=events, acct=acct)
    state.apply_batch(b)
    return main.on_batch(state, b)


class Bot(unittest.TestCase):
    def setUp(self):
        main.candidates.clear()
        main.entry_prices.clear()

    def test_empty_batch_returns_a_list(self):
        self.assertEqual(drive([]), [])

    def test_buys_a_new_coin_once_within_the_size_cap(self):
        events = [create(MINT, 100), trade(MINT, 100, SOL // 2)]
        orders = drive(events)
        self.assertEqual(len(orders), 1)
        self.assertEqual(orders[0]["side"], "buy")
        self.assertEqual(orders[0]["mint"], MINT)
        self.assertEqual(orders[0]["quote_lamports"], min(SOL // 20, SOL // 2 * 100 // 10_000))
        # A second look at the same coin never buys again.
        again = drive([trade(MINT, 101, SOL)], acct={"cash_lamports": str(10 * SOL), "positions": []})
        self.assertEqual(again, [])

    def test_sells_the_whole_position_when_the_price_doubles(self):
        entry_vq, entry_vt = 30_000_000_000 + SOL // 2, 0
        entry_vt = 30_000_000_000 * 1_073_000_000_000_000 // entry_vq
        drive([create(MINT, 100), trade(MINT, 100, SOL // 2)])
        self.assertIn(MINT, main.entry_prices)
        tokens = 424_242
        acct = {"cash_lamports": str(10 * SOL), "positions": [{"mint": MINT, "token_amount": str(tokens), "cost_lamports": str(SOL // 20)}]}
        # A 30 SOL inflow pushes the reserve-implied price well past 2x entry.
        orders = drive([trade(MINT, 101, 30 * SOL)], acct=acct, seq=1)
        self.assertEqual(len(orders), 1)
        self.assertEqual(orders[0]["side"], "sell")
        self.assertEqual(orders[0]["mint"], MINT)
        self.assertEqual(int(orders[0]["token_amount"]), tokens)

    def test_holds_a_position_that_has_not_doubled(self):
        drive([create(MINT, 100), trade(MINT, 100, SOL // 2)])
        acct = {"cash_lamports": str(10 * SOL), "positions": [{"mint": MINT, "token_amount": "1000", "cost_lamports": str(SOL // 20)}]}
        orders = drive([trade(MINT, 101, SOL)], acct=acct, seq=1)
        self.assertEqual(orders, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
