"""Demonstrație: ce face levierul cu tranzacțiile deja simulate. APROXIMATIV, nu e backtest de futures.

Presupuneri: tranzacțiile se compun pe rând, în ordinea închiderii; comisioanele cresc odată cu poziția;
dobândă 0,03% pe zi pe toată poziția când levier > 1; poziția e lichidată (pierzi banii puși în ea)
dacă prețul merge contra cu 95% din 1/levier.
"""

import glob
import json
import zipfile

import pandas as pd

UD = "/freqtrade/user_data"
FUNDING = 0.0003
px = {}


def trades(folder):
    z = zipfile.ZipFile(glob.glob(f"{UD}/{folder}/*.zip")[0])
    n = next(n for n in z.namelist() if n.endswith(".json") and not n.endswith("_config.json"))
    return sorted(next(iter(json.loads(z.read(n))["strategy"].values()))["trades"], key=lambda t: t["close_date"])


def worst_move(t, tf):
    key = (t["pair"].replace("/", "_"), tf)
    if key not in px:
        px[key] = pd.read_feather(f"{UD}/data/lucru/{key[0]}-{tf}.feather").set_index("date")["low"]
    low, a, b = px[key], pd.Timestamp(t["open_date"]), pd.Timestamp(t["close_date"])
    part = low[(low.index >= a) & ((low.index <= b) if t["exit_reason"] == "stop_loss" else (low.index < b))]
    return min(part.min() / t["open_rate"] - 1 if len(part) else 0, t["close_rate"] / t["open_rate"] - 1)


def simulate(tr, tf, lev, share):
    """share = partea din cont pusă pe tranzacție (None = cât punea robotul)."""
    equity = peak = 1000.0
    dd, liquidated = 0.0, 0
    used, running = [], 1000.0
    for t in tr:                                   # partea folosită de robot din contul de atunci
        used.append(t["stake_amount"] / running)
        running += t["profit_abs"]
    for t, s in zip(tr, used):
        s = share or s
        days = t["trade_duration"] / 1440
        if lev > 1 and worst_move(t, tf) <= -0.95 / lev:
            change, liquidated = -s, liquidated + 1
        else:
            r = t["profit_ratio"] - (FUNDING * days if lev > 1 else 0)
            change = max(s * lev * r, -s)
        equity *= 1 + change
        peak = max(peak, equity)
        dd = max(dd, 1 - equity / peak)
    return equity, dd, liquidated


SETS = [(f"{name} 4h, {label}", f"{folder}/{s}-4h-{key}-baza", "15m")
        for name, s in (("Trend", "TrendEMA"), ("Spargere", "BreakoutDonchian"), ("Revenire", "RevenireRSI"))
        for label, folder, key in (("EUR 2024-25", "backtest_results", "eur"), ("USDT 2021-24", "backtest_results", "usdt"),
                                   ("EUR 2026 H1", "backtest_results_val", "val"))
        if not (name == "Revenire" and key == "val")]
SETS.append(("Săptămânal, USDT 2018-20", "backtest_results_saptamanal", "1d"))

print("1.000 la început. Suma la final (cea mai mare scădere; lichidări)\n")
for title, share in (("A. Poziții cât punea robotul", None), ("B. 'Tot contul': 50% pe BTC + 50% pe ETH", 0.5)):
    print(title)
    print(f"{'':28s}" + "".join(f"{f'levier {l}x':>26s}" for l in (1, 3, 10)))
    for name, folder, tf in SETS:
        tr, cells = trades(folder), []
        for lev in (1, 3, 10):
            eq, dd, liq = simulate(tr, tf, lev, share)
            cells.append(f"{eq:,.0f} (-{100 * dd:.0f}%; {liq})".replace(",", "."))
        print(f"{name:28s}" + "".join(f"{c:>26s}" for c in cells))
    print()
