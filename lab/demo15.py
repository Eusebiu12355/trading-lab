"""Robotul de 15 minute al utilizatorului (robot_demo.py), pe bani de joacă. PICAT la test.

Regula neschimbată: închidere peste maximul celor 48 de lumânări dinainte = cumpără tot;
sub minimul celor 24 = vinde tot; fără stop; 5000 € pe monedă (10.000 în total, din 2026-12-31).
Din 2026-12-30 cost 0,25% pe operațiune (comision + preț mai prost), ca la ceilalți roboți.
Fără fișier de stare: se reface de fiecare dată de la START. Trimiterea o face semnale.py.
"""
PAIRS = ("BTC-EUR", "ETH-EUR")
M15 = 15 * 60 * 1000
CAPITAL, COST = 5000.0, 0.0025
START = 1798555500000  # ms UTC, momentul pornirii


def candles(get, pair):
    """Lumânări 15m închise, de la 48 înainte de START până acum."""
    rows, after, first = {}, "", START - 60 * M15
    while True:
        data = get(f"https://eea.okx.com/api/v5/market/history-candles?instId={pair}&bar=15m&limit=100{after}")["data"]
        for r in data:
            if r[8] == "1":
                rows[int(r[0])] = (int(r[0]), *map(float, r[1:5]))
        if not data or int(data[-1][0]) <= first:
            break
        after = f"&after={data[-1][0]}"
    return [rows[k] for k in sorted(rows) if k >= first]


def replay(c, start):
    """Întoarce (bani, cantitate, prețul cumpărării, operațiuni). Operațiune = (ora, tip, preț, total, rezultat)."""
    money, qty, bought, ops = CAPITAL, 0.0, 0.0, []
    for i in range(48, len(c)):
        closed, price = c[i][0] + M15, c[i][4]
        if closed <= start:
            continue
        if not qty and price > max(x[2] for x in c[i - 48:i]):
            qty, money, bought = money * (1 - COST) / price, 0.0, price
            ops.append((closed, "CUMPĂRĂ", price, qty * price, None))
        elif qty and price < min(x[3] for x in c[i - 24:i]):
            money, qty = qty * price * (1 - COST), 0.0
            ops.append((closed, "VINDE", price, money, price * (1 - COST) ** 2 / bought - 1))
    return money, qty, bought, ops
