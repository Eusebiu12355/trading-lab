#!/usr/bin/env python3
"""Poate o regulă să ghicească direcția BTC peste 2 minute? Plus: ce pățește un cont de 1000."""
import json
import time
import urllib.request
from datetime import datetime

PAYOUT = 0.92


def fetch(start="2025-11-01", end="2026-01-01"):
    ms = lambda s: int(datetime.fromisoformat(s + "T00:00+00:00").timestamp() * 1000)
    after, rows = ms(end), {}
    while after > ms(start):
        url = ("https://www.okx.com/api/v5/market/history-candles?bar=1m&limit=100"
               f"&instId=BTC-USDT&after={after}")
        for attempt in range(6):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "lab"})
                with urllib.request.urlopen(req, timeout=30) as r:
                    data = json.load(r)["data"]
                break
            except Exception:
                if attempt == 5:
                    raise
                time.sleep(2)
        if not data:
            break
        rows.update({int(d[0]): float(d[4]) for d in data if int(d[0]) >= ms(start)})
        after = int(data[-1][0])
        time.sleep(0.12)
    return [rows[t] for t in sorted(rows)]


def rules(c):
    """Pentru fiecare minut: +1 = sus, -1 = jos, 0 = nu pariază. Folosește doar trecutul."""
    ema, gain, loss = c[0], 0.0, 0.0
    out = []
    for i, x in enumerate(c):
        ema += (x - ema) * 2 / 21
        ch = x - c[i - 1] if i else 0.0
        gain += (max(ch, 0) - gain) / 14
        loss += (max(-ch, 0) - loss) / 14
        rsi = 100 * gain / (gain + loss) if gain + loss else 50
        sign = (ch > 0) - (ch < 0)
        sma = sum(c[i - 49:i + 1]) / 50 if i >= 49 else x
        out.append({"urmează ultimul minut": sign, "invers față de ultimul minut": -sign,
                    "trend (media 20)": (x > ema) - (x < ema), "RSI 30/70": (rsi < 30) - (rsi > 70),
                    "tip scanner (trend + pantă)": 1 if x > ema > sma else -1 if x < ema < sma else 0})
    return out


def score(c, sig, lo, hi):
    out = {}
    for name in sig[0]:
        win = total = 0
        for i in range(max(lo, 50), hi - 2, 2):      # pariuri care nu se suprapun
            move = c[i + 2] - c[i]
            if sig[i][name] and move:                  # egalitate = bani înapoi
                total += 1
                win += (move > 0) == (sig[i][name] > 0)
        out[name] = (win, total)
    return out


if __name__ == "__main__":
    c = fetch()
    sig = rules(c)
    print(f"{len(c)} minute. Ca să ieși pe zero trebuie peste {1 / (1 + PAYOUT):.1%} ghicite.")
    half = len(c) // 2
    for label, lo, hi in (("noiembrie", 0, half), ("decembrie", half, len(c))):
        print(label)
        for name, (w, n) in score(c, sig, lo, hi).items():
            print(f"  {name:30s} {w / n:.2%} din {n}")
    print("Cont de 1000, ghicești jumătate (caz tipic):")
    for f in (0.01, 0.05):
        for n in (100, 500):
            print(f"  miză {f:.0%}, {n} pariuri: {1000 * ((1 + PAYOUT * f) * (1 - f)) ** (n // 2):.0f}")
