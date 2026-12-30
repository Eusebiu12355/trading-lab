"""Binare și forex cu levier pe trecut. Criteriile: rapoarte/criterii_binar_levier.md.
Rulare: python3 lab/test_binar_levier.py folder_pentru_date
"""
import json
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

import rapid
import semnale as s
import test_demo15 as t

SPLIT = datetime(2025, 7, 1, tzinfo=timezone.utc).timestamp() * 1000


def binary_rules(c):
    """Pentru fiecare lumânare: +1 urcă, -1 coboară, 0 fără pariu."""
    close = np.array([x[4] for x in c])
    n = len(close)
    d = np.sign(np.diff(close, prepend=close[0]))
    r = np.array(rapid.rsi(list(close)))
    e20 = np.array([v or 0 for v in s.ema(list(close), 20)])
    e100 = np.array([v or 0 for v in s.ema(list(close), 100)])
    boll = np.zeros(n)
    brk = np.zeros(n)
    for i in range(48, n):
        w = close[i - 19:i + 1]
        m, sd = w.mean(), w.std()
        boll[i] = -1 if close[i] > m + 2 * sd else 1 if close[i] < m - 2 * sd else 0
        brk[i] = 1 if close[i] > close[i - 48:i].max() else -1 if close[i] < close[i - 48:i].min() else 0
    three = np.where((d == np.roll(d, 1)) & (d == np.roll(d, 2)), -d, 0)
    return {"urmează ultima bară": d, "contra ultimei bare": -d,
            "RSI extrem": np.where(r < 30, 1, np.where(r > 70, -1, 0)), "benzi Bollinger": boll,
            "trend": np.where(e20 > e100, 1, -1), "spargere": brk, "contra după 3 la fel": three}


def features(close):
    ret = np.diff(close, prepend=close[0]) / close
    x = np.stack([np.roll(ret, k) for k in range(8)], axis=1)
    return x / (x.std() or 1)


def binar(folder):
    data = [t.descarca(p, "15m", folder) for p in ("BTC-USDT", "ETH-USDT")]
    train, test, learn = {}, {}, []
    for c in data:
        close = np.array([x[4] for x in c])
        ts = np.array([x[0] for x in c])
        move = np.sign(np.diff(close, append=close[-1]))
        idx = np.arange(len(c))
        a = (idx >= 100) & (idx < len(c) - 1) & (ts < SPLIT)
        b = (idx < len(c) - 1) & (ts >= SPLIT)
        x = features(close)
        learn.append((x[a], (move[a] > 0).astype(float), x, a, b, move))
        for name, sig in binary_rules(c).items():
            for store, mask in ((train, a), (test, b)):
                on = mask & (sig != 0)
                w, total = store.get(name, (0, 0))
                store[name] = (w + int((sig[on] == move[on]).sum()), total + int(on.sum()))
    # regresie logistică: învață numai din bucata de învățare
    xs = np.concatenate([v[0] for v in learn])
    ys = np.concatenate([v[1] for v in learn])
    w = np.zeros(8)
    for _ in range(500):
        w -= 0.5 * xs.T @ (1 / (1 + np.exp(-xs @ w)) - ys) / len(ys)
    for _, _, x, a, b, move in learn:
        p = 1 / (1 + np.exp(-x @ w))
        sig = np.where(p > 0.51, 1, np.where(p < 0.49, -1, 0))
        for store, mask in ((train, a), (test, b)):
            on = mask & (sig != 0)
            win, total = store.get("învățare (AI simplu)", (0, 0))
            store["învățare (AI simplu)"] = (win + int((sig[on] == move[on]).sum()), total + int(on.sum()))
    print("BINARE (prag: 55,6%)")
    for name in sorted(train, key=lambda k: -train[k][0] / max(train[k][1], 1)):
        (a, m), (b, n) = train[name], test[name]
        print(f"  {name:22} învățare {100 * a / m:.1f}% ({m}) | nevăzut {100 * b / max(n, 1):.1f}% ({n})")


def fx_rules(c):
    close = [x[4] for x in c]
    n = len(close)
    fast, slow, r = s.ema(close, 10), s.ema(close, 50), rapid.rsi(close)
    trend = [0 if slow[i] is None else 1 if fast[i] > slow[i] else -1 for i in range(n)]
    brk, pos = [0] * n, 0
    for i in range(20, n):
        if close[i] > max(x[2] for x in c[i - 20:i]):
            pos = 1
        elif close[i] < min(x[3] for x in c[i - 20:i]):
            pos = -1
        brk[i] = pos
    rev, pos = [0] * n, 0
    for i in range(14, n):
        if r[i] < 30:
            pos = 1
        elif r[i] > 70:
            pos = -1
        elif (pos == 1 and r[i] > 50) or (pos == -1 and r[i] < 50):
            pos = 0
        rev[i] = pos
    step = [0] + [1 if close[i] > close[i - 1] else -1 for i in range(1, n)]
    return {"trend": trend, "spargere": brk, "revenire RSI": rev,
            "urmează ziua": step, "contra zilei": [-x for x in step]}


def trade(c, sig, lev, first, last):
    """10.000 puși; poziția se hotărăște la închidere și se ține o zi."""
    money, held = 10_000.0, 0
    for i in range(first, last - 1):
        side, p = sig[i], c[i][4]
        money *= 1 - lev * 0.0001 * abs(side - held)
        held = side
        if not side:
            continue
        worst = (c[i + 1][3] if side > 0 else c[i + 1][2]) / p - 1
        floor = lev / 60   # închidere forțată: la jumătate din garanția cerută (levier maxim 30)
        if 1 + side * worst * lev <= floor:
            money, held = money * floor, 0
            continue
        money *= max(0.0, 1 + side * (c[i + 1][4] / p - 1) * lev - 0.00005 * lev)
    return money


def forex():
    data = []
    for p in ("EURUSD", "GBPUSD"):
        url = f"https://api.kraken.com/0/public/OHLC?pair={p}&interval=1440"
        rows = next(v for k, v in json.load(urllib.request.urlopen(url, timeout=30))["result"].items() if k != "last")
        data.append([(x[0] * 1000, *map(float, x[1:5])) for x in rows[:-1]])
    out = {}
    for c in data:
        cut = int(len(c) * 0.6)
        for name, sig in fx_rules(c).items():
            row = out.setdefault(name, [0, 0, 0, 0])
            row[0] += trade(c, sig, 10, 50, cut) / 2
            for k, lev in enumerate((1, 10, 30), 1):
                row[k] += trade(c, sig, lev, cut, len(c)) / 2
    print("FOREX (din 10.000)")
    for name, (a, b1, b10, b30) in sorted(out.items(), key=lambda kv: -kv[1][0]):
        print(f"  {name:14} învățare x10: {a:7.0f} | nevăzut x1: {b1:6.0f}  x10: {b10:6.0f}  x30: {b30:6.0f}")


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    binar(folder)
    forex()
