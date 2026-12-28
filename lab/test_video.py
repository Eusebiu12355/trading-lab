#!/usr/bin/env python3
"""Etapa 3h: regula "lumânare de elan" pe 4h dintr-un video TradeIQ. Criteriile sunt în JURNAL.md."""
import json
import time
import urllib.request
from datetime import datetime, timezone

from test_momentum import CAPITAL, stats

COINS = "BTC ETH SOL BNB XRP".split()


def ms(s):
    return int(datetime.fromisoformat(s + "T00:00+00:00").timestamp() * 1000)


def fetch(coin, start="2020-09-01", end="2026-07-01"):
    after, rows = ms(end), {}
    while after > ms(start):
        url = ("https://www.okx.com/api/v5/market/history-candles?bar=4H&limit=100"
               f"&instId={coin}-USDT&after={after}")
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
        rows.update({int(d[0]): tuple(float(x) for x in d[1:5]) for d in data})
        after = int(data[-1][0])
        time.sleep(0.12)
    return rows


def signals(rows, exit_needs_break=True):
    """t -> (intrare, ieșire, ATR), calculate din lumânarea închisă t."""
    ts = sorted(rows)
    out, atr, ema = {}, None, rows[ts[0]][3]
    for i, t in enumerate(ts):
        o, h, low, c = rows[t]
        prev = rows[ts[i - 1]][3] if i else c
        tr = max(h - low, abs(h - prev), abs(low - prev))
        base = atr if atr is not None else tr          # ATR dinaintea lumânării
        atr = tr if atr is None else atr + (tr - atr) / 14
        ema += (c - ema) * 2 / 201
        entry = exit_ = False
        if i >= 200 and h > low:
            big = h - low >= 2 * base
            high20 = max(rows[x][1] for x in ts[i - 20:i])
            low20 = min(rows[x][2] for x in ts[i - 20:i])
            entry = big and c >= h - (h - low) / 4 and c > high20 and c > ema
            exit_ = big and c <= low + (h - low) / 4 and (c < low20 or not exit_needs_break)
        out[t] = (entry, exit_, atr)
    return out


def run(data, sig, fee, start, end):
    times = sorted({t for c in data for t in data[c] if ms(start) <= t < ms(end)})
    cash, held, curve, trades = CAPITAL, {}, [], []
    last, seen = {}, {c: None for c in data}           # ultimul preț și ultimul semnal închis

    def sell(c, price):
        nonlocal cash
        qty, entry, stop = held.pop(c)
        cash += qty * price * (1 - fee)
        trades.append((price * (1 - fee) - entry * (1 + fee)) / (entry - stop))

    for t in times:
        now = [c for c in data if t in data[c]]
        for c in now:                                   # ieșiri la deschidere
            if c in held and seen[c] and seen[c][1]:
                sell(c, data[c][t][0])
        for c in now:                                   # intrări la deschidere
            if c not in held and seen[c] and seen[c][0] and len(held) < 2:
                price, dist = data[c][t][0], 1.5 * seen[c][2]
                equity = cash + sum(q * last[k] for k, (q, _, _) in held.items())
                amount = min(0.005 * equity * price / dist, 0.25 * equity, cash)
                if 0 < dist < price and amount > 0:
                    cash -= amount
                    held[c] = [amount / (price * (1 + fee)), price, price - dist]
        for c in now:
            o, _, low, close = data[c][t]
            if c in held and low <= held[c][2]:
                sell(c, min(o, held[c][2]))
            last[c], seen[c] = close, sig[c][t]
        curve.append(cash + sum(q * last[c] for c, (q, _, _) in held.items()))
    for c in list(held):
        sell(c, last[c])
    curve[-1] = cash
    return curve, trades


def report(label, data, sig, fee, start, end):
    curve, trades = run(data, sig, fee, start, end)
    p, dd = stats(curve)
    wins, losses = sum(r for r in trades if r > 0), -sum(r for r in trades if r <= 0)
    best3 = sum(sorted(trades)[-3:])
    print(f"{label:34s} profit {p:+7.1%}  scădere {dd:5.1%}  {len(trades):3d} tranz.  "
          f"câștigă {sum(r > 0 for r in trades) / len(trades):4.0%}  PF {wins / losses:.2f}  "
          f"total {sum(trades):+.0f}R  fără cele mai bune 3: {sum(trades) - best3:+.0f}R")


if __name__ == "__main__":
    data = {c: fetch(c) for c in COINS}
    for c in COINS:
        print(f"{c}: {datetime.fromtimestamp(min(data[c]) / 1000, timezone.utc):%Y-%m-%d} - "
              f"{datetime.fromtimestamp(max(data[c]) / 1000, timezone.utc):%Y-%m-%d}")
    for title, need in (("PRINCIPAL (ieșire = opusul exact)", True), ("informativ (ieșire fără spargere)", False)):
        print(title)
        sig = {c: signals(data[c], need) for c in COINS}
        for fee in (0.0025, 0.001):
            report(f"  2021-2025, comision {fee:.2%}", data, sig, fee, "2021-01-01", "2026-01-01")
            report(f"  ian-iun 2026, comision {fee:.2%}", data, sig, fee, "2026-01-01", "2026-07-01")
        for y in range(2021, 2026):
            report(f"  doar {y}, comision 0.25%", data, sig, 0.0025, f"{y}-01-01", f"{y + 1}-01-01")
