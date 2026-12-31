"""Robotul "Turbo" pe Solana, numai pe joacă: cumpără sub banda Bollinger (15m), vinde la medie.

Iese și la -2% sau după 24 de ore. 10.000 € de joacă, toți într-o poziție, cost 0,25% pe operațiune.
"""
import demo15

PAIRS = ("SOL-EUR",)
CAPITAL, COST = 10_000.0, 0.0025
START = 1798675200000  # ms UTC, momentul pornirii


def replay(c, start, cost=COST):
    """Ca demo15.replay: (bani, cantitate, prețul cumpărării, operațiuni)."""
    money, qty, bought, age, ops = CAPITAL, 0.0, 0.0, 0, []
    for i in range(48, len(c)):
        closed, price = c[i][0] + demo15.M15, c[i][4]
        if closed <= start:
            continue
        w = [x[4] for x in c[i - 19:i + 1]]
        mean = sum(w) / 20
        sd = (sum((x - mean) ** 2 for x in w) / 20) ** 0.5
        if not qty:
            if price < mean - 2 * sd:
                qty, money, bought, age = money * (1 - cost) / price, 0.0, price, 0
                ops.append((closed, "CUMPĂRĂ", price, qty * price, None))
        else:
            age += 1
            if price >= mean or price <= bought * 0.98 or age >= 96:
                money, qty = qty * price * (1 - cost), 0.0
                ops.append((closed, "VINDE", price, money, price * (1 - cost) ** 2 / bought - 1))
    return money, qty, bought, ops
