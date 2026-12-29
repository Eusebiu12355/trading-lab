"""Robotul rapid, pe bani de joacă: cumpără pe scădere bruscă, vinde pe revenire (15m).

RSI(14) < 30 = cumpără tot; vinde la RSI > 55, la -2% sau după 24 de ore.
1000 € pe monedă, cost 0,12% pe operațiune (ca la robotul de 15 minute).
"""
import demo15

CAPITAL, COST, N = 1000.0, 0.0012, 14
START = 1798577100000  # ms UTC, momentul pornirii


def rsi(close):
    out, up, down = [50.0] * len(close), 0.0, 0.0
    for i in range(1, len(close)):
        d = close[i] - close[i - 1]
        k = i if i <= N else N  # medie simplă la început, apoi netezire Wilder
        up += (max(d, 0) - up) / k
        down += (max(-d, 0) - down) / k
        if i >= N:
            out[i] = 100 * up / (up + down) if up + down else 50.0
    return out


def replay(c, start, cost=COST):
    """Ca demo15.replay. Vinde doar la închiderea unei lumânări."""
    money, qty, bought, age, ops = CAPITAL, 0.0, 0.0, 0, []
    strength = rsi([x[4] for x in c])
    for i in range(48, len(c)):
        closed, price = c[i][0] + demo15.M15, c[i][4]
        if closed <= start:
            continue
        if not qty:
            if strength[i] < 30:
                qty, money, bought, age = money * (1 - cost) / price, 0.0, price, 0
                ops.append((closed, "CUMPĂRĂ", price, qty * price, None))
        else:
            age += 1
            if strength[i] > 55 or price <= bought * 0.98 or age >= 96:
                money, qty = qty * price * (1 - cost), 0.0
                ops.append((closed, "VINDE", price, money, price * (1 - cost) ** 2 / bought - 1))
    return money, qty, bought, ops
