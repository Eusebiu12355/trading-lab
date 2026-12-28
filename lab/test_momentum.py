#!/usr/bin/env python3
"""Etapa 3f: în fiecare lună, cele mai puternice 3 monede din 10. Criteriile sunt în JURNAL.md."""
import json
import time
import urllib.request
from datetime import datetime, timezone

COINS = "BTC ETH SOL XRP ADA DOGE LTC LINK DOT AVAX".split()
SIZE, TOP, LOOKBACK, STOP, FEE, CAPITAL = 0.10, 3, 90, 0.20, 0.0025, 1000.0


def day(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).date()


def fetch(coin, start="2020-01-01", end="2026-01-01"):
    ms = lambda s: int(datetime.fromisoformat(s + "T00:00+00:00").timestamp() * 1000)
    after, rows = ms(end), {}
    while after > ms(start):
        url = ("https://www.okx.com/api/v5/market/history-candles?bar=1Dutc&limit=100"
               f"&instId={coin}-USDT&after={after}")
        req = urllib.request.Request(url, headers={"User-Agent": "lab"})
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.load(r)["data"]
        if not data:
            break
        for d in data:
            rows[day(int(d[0]))] = tuple(float(x) for x in d[1:5])  # open, high, low, close
        after = int(data[-1][0])
        time.sleep(0.15)
    return rows


def run(data, fee=FEE, start="2021-01-01", stop=STOP):
    days = sorted(d for d in data["BTC"] if str(d) >= start)
    hist = {c: sorted(data[c]) for c in data}
    cash, held, curve, trades = CAPITAL, {}, [], []   # held: monedă -> [cantitate, preț cumpărare]

    def sell(c, price):
        nonlocal cash
        qty, entry = held.pop(c)
        cash += qty * price * (1 - fee)
        trades.append(price * (1 - fee) / (entry * (1 + fee)) - 1)

    for i, d in enumerate(days):
        if i == 0 or d.month != days[i - 1].month:
            score = {}
            for c in data:
                past = [x for x in hist[c] if x < d]          # doar zile închise
                if d in data[c] and len(past) > LOOKBACK:
                    score[c] = data[c][past[-1]][3] / data[c][past[-1 - LOOKBACK]][3] - 1
            top = [c for c in sorted(score, key=score.get, reverse=True)[:TOP] if score[c] > 0]
            for c in [c for c in held if c not in top]:
                sell(c, data[c][d][0])
            equity = cash + sum(q * data[c][d][0] for c, (q, _) in held.items())
            for c in top:
                if c not in held and cash >= SIZE * equity:
                    price = data[c][d][0]
                    cash -= SIZE * equity
                    held[c] = [SIZE * equity / (price * (1 + fee)), price]
        for c in list(held):
            o, _, low, _ = data[c][d]
            if low <= held[c][1] * (1 - stop):
                sell(c, min(o, held[c][1] * (1 - stop)))
        curve.append(cash + sum(q * data[c][d][3] for c, (q, _) in held.items()))
    for c in list(held):
        sell(c, data[c][days[-1]][3])
    curve[-1] = cash
    return curve, trades


def hold(data, fee=FEE, start="2021-01-01", share=SIZE * TOP):
    """Reper: aceeași sumă investită (30%), împărțită egal între monedele existente la start."""
    days = sorted(d for d in data["BTC"] if str(d) >= start)
    coins = [c for c in data if days[0] in data[c]]
    qty = {c: CAPITAL * share / len(coins) / (data[c][days[0]][0] * (1 + fee)) for c in coins}
    last = {c: data[c][days[0]][3] for c in coins}
    curve = []
    for d in days:
        last.update({c: data[c][d][3] for c in coins if d in data[c]})
        curve.append(CAPITAL * (1 - share) + sum(qty[c] * last[c] for c in coins))
    return curve, coins


def stats(curve):
    peak, dd = CAPITAL, 0.0
    for v in curve:
        peak = max(peak, v)
        dd = max(dd, 1 - v / peak)
    return curve[-1] / CAPITAL - 1, dd


if __name__ == "__main__":
    data = {c: fetch(c) for c in COINS}
    for c in COINS:
        print(f"{c:5s} date: {min(data[c])} - {max(data[c])} ({len(data[c])} zile)")
    for label, fee in (("cu comisioane", FEE), ("fără comisioane", 0.0), ("comision dublu", 0.003)):
        curve, trades = run(data, fee)
        p, dd = stats(curve)
        print(f"Regula, {label}: profit {p:+.1%}, scădere max {dd:.1%}, {len(trades)} tranzacții, "
              f"{sum(t > 0 for t in trades)} pe plus, final {curve[-1]:.0f}")
    curve, coins = hold(data)
    p, dd = stats(curve)
    print(f"Reper cumpără și ține 30% ({len(coins)} monede): profit {p:+.1%}, scădere max {dd:.1%}")
    curve, _ = run(data)
    for y in range(2021, 2026):
        days = sorted(d for d in data["BTC"] if str(d) >= "2021-01-01")
        idx = [i for i, d in enumerate(days) if d.year == y]
        base = curve[idx[0] - 1] if idx[0] else CAPITAL
        print(f"  {y}: {curve[idx[-1]] / base - 1:+.1%}")
