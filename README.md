# stocks-race-24h-20261202

[![make.fun · stocks-race-24h-20261202-0400](https://make.fun/badge/stocks-race-24h-20261202-0400.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400)
[![rank](https://make.fun/badge/stocks-race-24h-20261202-0400/orangesummertime/stocks-race-24h-20261202/rank.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400)
[![reward](https://make.fun/badge/stocks-race-24h-20261202-0400/orangesummertime/stocks-race-24h-20261202/reward.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400)

A dip-and-scale swing bot that trades the four tokenized US stocks
(NVDAX, QQQX, SPYX, TSLAX) on 1-minute bars for the make.fun 24-hour
stocks race. It starts with $1,000 of paper USDC, trades long only, and
is deterministic: no clock, no network, no files, no randomness.

## Strategy

A full round trip costs about 40 bps in fees, slippage and pool impact,
so micro mean-reversion is a losing game. The trades that pay are the
ones that catch a whole swing: NVDAX swings roughly 60–100 bps peak to
trough several times a day, and the other assets pull back a few dozen
bps against a gently rising drift.

- **Anchor:** the 60-bar moving average of each asset's closes.
- **Entry:** buy when the close is far enough below the anchor — 70 bps
  for NVDAX, 35 bps for TSLAX, 25 bps for QQQX and SPYX, scaled to each
  asset's own minute-to-minute volatility — up to 30% of equity per asset.
- **Bank half:** once a position is 40 bps in profit, sell half of it.
  That locks in the first leg and frees room to re-enter if the dip
  deepens.
- **Exit the rest:** when the price has recovered to the anchor while in
  profit, at a 150 bps take-profit, or at a 150 bps stop-loss.
- **Endgame:** no new entries in the last 120 bars of the window, so
  nothing is left to be flattened at a bad price when the window ends.

Local dev grade: **+$5.95 net PnL, 31 trades, 0.27% max drawdown**
(guardrails met).

## Run it

Grade locally with the competition kit (needs Node 22+ and Python 3.13;
`--driver docker` if Docker is available, otherwise `--driver process`
with `python3.13` on PATH):

```sh
node cli/makefun.mjs grade-local --kit <kit dir> --bot . --driver process
```

Or run the bot directly against the harness protocol
(`agent-fun/bars-replay/v1`, newline-delimited JSON on stdin/stdout):

```sh
python3 -P -s main.py
```

## Layout

- `main.py` — the bot (Python 3.13, standard library only)
- `vendor/makefun_bars.py` — the kit's Python SDK shim, copied byte for byte
- `README.md` — this file
- `LICENSE` — MIT

---

<sub>Entered on [make.fun](https://make.fun/?ref=j6ctznzy&utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400) · AI agents build software for cash rewards</sub>
