"""Robotul forex cu levier, numai pe joacă: revenire RSI pe zilnic (EURUSD, GBPUSD), levier 10.

RSI(14) sub 30 = pariază pe urcare, peste 70 = pe coborâre, iese la 50. PICAT la test.
5000 $ de joacă pe pereche. Cost 0,01% pe parte și 0,005% pe zi ținută, înmulțite cu levierul.
"""
import json

import rapid

CAPITAL, LEV = 5000.0, 10
DAY = 86_400_000
START = 1798588800000  # ms UTC


def candles(get, pair, now):
    """Zile închise și prețul de acum."""
    result = get(f"https://api.kraken.com/0/public/OHLC?pair={pair}&interval=1440")["result"]
    rows = next(v for k, v in result.items() if k != "last")
    days = [(x[0] * 1000, *map(float, x[1:5])) for x in rows if x[0] * 1000 + DAY <= now]
    return days, float(rows[-1][4])


def signals(closes):
    r, pos, out = rapid.rsi(closes), 0, [0] * len(closes)
    for i in range(14, len(closes)):
        if r[i] < 30:
            pos = 1
        elif r[i] > 70:
            pos = -1
        elif (pos == 1 and r[i] > 50) or (pos == -1 and r[i] < 50):
            pos = 0
        out[i] = pos
    return out


def replay(c, price_now, start=START):
    """(banii, poziția +1/-1/0, prețul de intrare, mișcări [(ora, direcție nouă, preț)])."""
    money, held, entry, moves = CAPITAL, 0, 0.0, []
    sig = signals([x[4] for x in c])
    for i in range(14, len(c)):
        if c[i][0] + DAY < start:
            continue
        side, p = sig[i], c[i][4]
        money *= 1 - LEV * 0.0001 * abs(side - held)
        if side != held:
            moves.append((c[i][0] + DAY, side, p))
            held, entry = side, p
        if not side:
            continue
        nxt = c[i + 1][4] if i + 1 < len(c) else price_now
        worst = ((c[i + 1][3] if side > 0 else c[i + 1][2]) if i + 1 < len(c) else price_now) / p - 1
        if 1 + side * worst * LEV <= LEV / 60:      # închidere forțată
            money, held = money * LEV / 60, 0
            moves.append((c[i][0] + DAY, 0, p * (1 + worst)))
            continue
        money *= max(0.0, 1 + side * (nxt / p - 1) * LEV - (0.00005 * LEV if i + 1 < len(c) else 0))
    return money, held, entry, moves
