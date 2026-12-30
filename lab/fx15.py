"""Forex și Levier pe 15 minute, numai pe joacă: revenire la medie (benzi Bollinger 20, 2).

Peste banda de sus = pariază pe coborâre, sub cea de jos = pe urcare. Iese când prețul revine la medie,
la 0,5% pierdere de preț sau după 24 de ore. Cost 0,01% pe parte, înmulțit cu levierul. Netestat pe termen lung.
Kraken dă doar 7,5 zile de lumânări, de aceea se păstrează o arhivă (agent/fx15.json).
Rulare: python3 lab/fx15.py  (completează arhiva)
"""
import json
import os
from pathlib import Path

PAIRS = ("EURUSD", "GBPUSD")
M15 = 15 * 60 * 1000
COST, STOP, MAXBARS = 0.0001, 0.005, 96
START = 1798672500000  # ms UTC
# (levier, banii de pornire pe pereche). Levier continuă de unde a ajuns varianta zilnică.
BOTS = {"Forex": (1, {"EURUSD": 5000.0, "GBPUSD": 5000.0}),
        "Levier": (10, {"EURUSD": 4846.29, "GBPUSD": 4866.92})}
FILE = Path(__file__).resolve().parents[1] / "agent" / "fx15.json"


def archive():
    path = Path(os.environ.get("FX15_FILE") or FILE)
    return json.loads(path.read_text()) if path.exists() else {}


def candles(get, pair, old=None):
    """Lumânări închise (ora, deschidere, maxim, minim, închidere): arhiva plus ce dă Kraken acum."""
    result = get(f"https://api.kraken.com/0/public/OHLC?pair={pair}&interval=15")["result"]
    rows = next(v for k, v in result.items() if k != "last")
    merged = {r[0]: tuple(r) for r in (old or {}).get(pair, [])}
    for x in rows[:-1]:
        merged[x[0] * 1000] = (x[0] * 1000, *map(float, x[1:5]))
    return [merged[k] for k in sorted(merged) if k >= START - 40 * M15]


def replay(c, lev, capital, start=START):
    """(banii cu poziția deschisă evaluată, direcția, prețul de intrare, tranzacții [(ora, intrare, ieșire, câștig)])."""
    money, side, entry, put, age, trades = capital, 0, 0.0, 0.0, 0, []
    for i in range(19, len(c)):
        closed, p = c[i][0] + M15, c[i][4]
        if closed <= start:
            continue
        w = [x[4] for x in c[i - 19:i + 1]]
        mean = sum(w) / 20
        sd = (sum((x - mean) ** 2 for x in w) / 20) ** 0.5
        if side:
            age += 1
            if side * (p - mean) >= 0 or side * (p / entry - 1) <= -STOP or age >= MAXBARS:
                money = max(0.0, put * (1 + lev * (side * (p / entry - 1) - 2 * COST)))
                trades.append((closed, entry, p, money - put))
                side = 0
        elif p > mean + 2 * sd or p < mean - 2 * sd:
            side, entry, put, age = (-1 if p > mean else 1), p, money, 0
    if side:
        money = max(0.0, put * (1 + lev * (side * (c[-1][4] / entry - 1) - 2 * COST)))
    return money, side, entry, trades


if __name__ == "__main__":
    import semnale

    old = archive()
    data = {p: candles(semnale.get, p, old) for p in PAIRS}
    FILE.write_text(json.dumps(data, separators=(",", ":")))
    print({p: len(v) for p, v in data.items()})
