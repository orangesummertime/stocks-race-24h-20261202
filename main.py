"""Dip-and-scale swing bot for the stocks race (NVDAX, QQQX, SPYX, TSLAX).

Idea: the four tokenized stocks drift gently upward over a day, but NVDAX
(and to a lesser degree TSLAX) swings roughly 60-100 bps peak to trough
several times a day. A full round trip costs about 40 bps in fees,
slippage and pool impact, so micro mean-reversion is a losing game; the
trades that pay are the ones that catch a whole swing.

The bot therefore only buys a real dislocation: a close far enough below
its 60-bar moving average — 70 bps for NVDAX, 35 bps for TSLAX, 25 bps for
QQQX and SPYX, scaled to each asset's own minute-to-minute volatility.
It buys up to 30% of equity per asset, banks half the position once it
is 40 bps in profit (which also frees room to re-enter if the dip
deepens), and lets the rest run until the price has recovered to the
moving average, a 150 bps take-profit, or a 150 bps stop-loss. No new
entries are opened in the last 120 bars of the window, so nothing is
left to be flattened at a bad price when the window ends.

Everything is deterministic: decisions use only the bars the harness
sent, integer arithmetic on the harness's own units, and constants below.
No clock, no network, no files, no randomness.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

# --- strategy constants (basis points unless noted) ---
SLOW_N = 60            # bars in the anchor moving average
# Buy when the close is this far below the 60-bar anchor. The threshold is
# per asset because the assets move at very different speeds: NVDAX swings
# ~9 bps a minute, TSLAX ~5 bps, QQQX ~2 bps and SPYX ~1.4 bps, so a
# dislocation that is routine noise for NVDAX is a real pullback for SPYX.
DIP_BPS = {"NVDAX": 70, "TSLAX": 35, "QQQX": 25, "SPYX": 25}
BUY_BPS = 3000         # target position size per asset, bps of equity
CAP_BPS = 3000         # max position value per asset, bps of equity
PARTIAL_BPS = 40       # bank half the position at this gain
TAKE_PROFIT_BPS = 150  # sell the rest at this gain
STOP_LOSS_BPS = 150    # sell everything at this loss
EXIT_BPS = 0           # sell the rest once recovered to the anchor, if in profit
STOP_ENTRY_BAR = 1320  # no new entries after this scored bar (window is 1440)
MAX_SLIPPAGE_BPS = 150  # fills land at the next bar's open; gaps are tiny
MIN_BUY_USDC = 1_000_000  # 1 USDC, in quote units

SYMBOLS = ("NVDAX", "QQQX", "SPYX", "TSLAX")


class AssetState:
    """Per-asset memory: recent closes and whether half the position was banked."""

    __slots__ = ("closes", "banked")

    def __init__(self):
        self.closes = []
        self.banked = False


class Bot:
    def __init__(self):
        self.assets = {s: AssetState() for s in SYMBOLS}

    def on_batch(self, state, batch):
        if state.warming_up:
            return []
        bar_index = state.seq - state.warmup_bars
        orders = []
        spend = 0
        for symbol in SYMBOLS:
            close = state.close(symbol)
            if close is None:
                continue
            asset = self.assets[symbol]
            asset.closes.append(close)
            if len(asset.closes) > SLOW_N + 2:
                asset.closes.pop(0)
            if len(asset.closes) < SLOW_N:
                continue
            anchor = sum(asset.closes[-SLOW_N:]) // SLOW_N
            if anchor <= 0:
                continue
            z_bps = (close - anchor) * 10_000 // anchor
            held = state.positions.get(symbol)
            held_qty = held.qty if held else 0
            held_cost = held.cost if held else 0
            held_value = state.value(symbol, held_qty) if held_qty else 0

            # --- exits first ---
            if held_qty:
                gain_bps = (held_value - held_cost) * 10_000 // held_cost if held_cost else 0
                if gain_bps >= PARTIAL_BPS and not asset.banked:
                    # Bank half: locks in the first leg and frees room to re-enter.
                    half = held_qty // 2
                    if half > 0:
                        orders.append({"side": "sell", "symbol": symbol, "qty": half,
                                       "max_slippage_bps": MAX_SLIPPAGE_BPS})
                        asset.banked = True
                        continue
                if (gain_bps >= TAKE_PROFIT_BPS or gain_bps <= -STOP_LOSS_BPS
                        or (z_bps >= EXIT_BPS and gain_bps > 0)):
                    orders.append({"side": "sell", "symbol": symbol, "qty": held_qty,
                                   "max_slippage_bps": MAX_SLIPPAGE_BPS})
                    asset.banked = False
                    continue

            # --- entries ---
            if bar_index >= STOP_ENTRY_BAR:
                continue
            if z_bps > -DIP_BPS[symbol]:
                continue
            cap_value = state.equity * CAP_BPS // 10_000
            room = cap_value - held_value
            if room < MIN_BUY_USDC:
                continue
            # Respect the harness's per-position weight cap as well.
            room = min(room, state.weight_room(symbol))
            amount = min(room, state.equity * BUY_BPS // 10_000)
            amount = min(amount, state.cash - spend)
            if amount < MIN_BUY_USDC:
                continue
            orders.append({"side": "buy", "symbol": symbol,
                           "notional_quote_units": amount,
                           "max_slippage_bps": MAX_SLIPPAGE_BPS})
            spend += amount
            asset.banked = False
        return orders


def main():
    bot = Bot()
    makefun_bars.run(bot.on_batch)


if __name__ == "__main__":
    main()
