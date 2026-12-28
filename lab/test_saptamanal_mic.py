#!/usr/bin/env python3
"""Etapa 3g: trendul săptămânal cu sume mai mici (10% pe monedă), 2021-2025. Criteriile: JURNAL.md."""
from datetime import timedelta

from test_momentum import CAPITAL, fetch, stats

SIZE, STOP, FEE = 0.10, 0.20, 0.0025


def run(data, fee=FEE, hold=False, start="2021-01-01"):
    days = sorted(d for d in data["BTC"] if str(d) >= start)
    cash, held, curve, trades = CAPITAL, {}, [], []

    def sell(c, price):
        nonlocal cash
        qty, entry = held.pop(c)
        cash += qty * price * (1 - fee)
        trades.append(price * (1 - fee) / (entry * (1 + fee)) - 1)

    def buy(c, price, equity):
        nonlocal cash
        cash -= SIZE * equity
        held[c] = [SIZE * equity / (price * (1 + fee)), price]

    for i, d in enumerate(days):
        if (hold and i == 0) or (not hold and d.weekday() == 0):
            for c in data:
                sundays = sorted(x for x in data[c] if x < d and x.weekday() == 6)[-20:]
                up = hold or (len(sundays) == 20 and sundays[-1] == d - timedelta(1)
                              and data[c][sundays[-1]][3] > sum(data[c][x][3] for x in sundays) / 20)
                equity = cash + sum(q * data[k][d][0] for k, (q, _) in held.items())
                if up and c not in held:
                    buy(c, data[c][d][0], equity)
                elif not up and c in held:
                    sell(c, data[c][d][0])
        if not hold:
            for c in list(held):
                o, _, low, _ = data[c][d]
                if low <= held[c][1] * (1 - STOP):
                    sell(c, min(o, held[c][1] * (1 - STOP)))
        curve.append(cash + sum(q * data[c][d][3] for c, (q, _) in held.items()))
    for c in list(held):
        sell(c, data[c][days[-1]][3])
    curve[-1] = cash
    return curve, trades


if __name__ == "__main__":
    data = {c: fetch(c) for c in ("BTC", "ETH")}
    for label, fee in (("cu comisioane", FEE), ("comision dublu", 0.003)):
        curve, trades = run(data, fee)
        p, dd = stats(curve)
        print(f"Regula, {label}: profit {p:+.1%}, scădere max {dd:.1%}, {len(trades)} tranzacții, "
              f"{sum(t > 0 for t in trades)} pe plus, final {curve[-1]:.0f}")
    p, dd = stats(run(data, hold=True)[0])
    print(f"Reper cumpără și ține 20%: profit {p:+.1%}, scădere max {dd:.1%}")
