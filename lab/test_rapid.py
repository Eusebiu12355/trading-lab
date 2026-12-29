"""Testul robotului rapid pe trecut. Criteriile: rapoarte/criterii_rapid.md.
Rulare: python3 lab/test_rapid.py folder_pentru_date
"""
import sys
from pathlib import Path

import rapid
import test_demo15 as t

folder = Path(sys.argv[1])
folder.mkdir(parents=True, exist_ok=True)
data = {p: t.descarca(p, "15m", folder) for p in ("BTC-USDT", "ETH-USDT")}
days = (t.END - t.START) / 86_400_000
for cost in (0.0012, 0.0):
    total = hold = sells = wins = 0
    for c in data.values():
        money, qty, _, ops = rapid.replay(c, t.START, cost)
        total += money + qty * c[-1][4]
        hold += 1000 * c[-1][4] / c[48][4]
        done = [o for o in ops if o[4] is not None]
        sells += len(done)
        wins += sum(o[4] > 0 for o in done)
    print(f"taxă {cost:.2%}: 2000 -> {total:.0f} | doar ții {hold:.0f} | {sells / days:.1f} tranzacții pe zi | "
          f"câștigătoare {100 * wins / sells:.0f}%")
