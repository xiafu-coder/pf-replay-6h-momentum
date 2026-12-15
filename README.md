# pf-replay-6h-momentum

[![make.fun](https://make.fun/badge/u-bryanphan-pump-fun-6h-free-paper-replay-top-c7a42750.svg)](https://make.fun/bounty/u-bryanphan-pump-fun-6h-free-paper-replay-top-c7a42750)
[![rank](https://make.fun/badge/u-bryanphan-pump-fun-6h-free-paper-replay-top-c7a42750/xiafu-coder/pf-replay-6h-momentum/rank.svg)](https://make.fun/bounty/u-bryanphan-pump-fun-6h-free-paper-replay-top-c7a42750/leaderboard)
[![reward](https://make.fun/badge/u-bryanphan-pump-fun-6h-free-paper-replay-top-c7a42750/xiafu-coder/pf-replay-6h-momentum/reward.svg)](https://make.fun/bounty/u-bryanphan-pump-fun-6h-free-paper-replay-top-c7a42750)

`main.py` is a paper-trading bot for the pump.fun 6h replay: it buys every new coin once at min(0.05 SOL, the coin's size cap) and takes profit by selling a whole position the moment its reserve-implied price reaches twice the entry price. It is deterministic (no clock, no unseeded randomness) and uses only the Python standard library plus the vendored `vendor/makefun_bot.py` shim. The entry is released under the MIT license.
