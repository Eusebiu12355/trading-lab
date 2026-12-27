"""Etapa 3d: scădere măsurată zi de zi (cu pozițiile deschise) și comparație cu cumpără și ține 40%."""

import glob
import json
import zipfile

import pandas as pd

UD = "/freqtrade/user_data"
FEE, START, END = 0.0025, 1000.0, pd.Timestamp("2021-01-01", tz="UTC")

z = zipfile.ZipFile(glob.glob(f"{UD}/backtest_results_saptamanal/*.zip")[0])
name = next(n for n in z.namelist() if n.endswith(".json") and not n.endswith("_config.json"))
res = next(iter(json.loads(z.read(name))["strategy"].values()))
first = pd.Timestamp(res["backtest_start"], tz="UTC")

px = {c: pd.read_feather(f"{UD}/data/lucru/{c}_USDT-1d.feather").set_index("date") for c in ("BTC", "ETH")}
px = {c: d[(d.index >= first) & (d.index < END)] for c, d in px.items()}
days = px["BTC"].index

equity = pd.Series(START, index=days)
for t in res["trades"]:
    opened = pd.Timestamp(t["open_date"]).floor("D")
    closed = pd.Timestamp(t["close_date"]).floor("D")
    cost = t["stake_amount"] * (1 + t["fee_open"])
    held = (days >= opened) & (days < closed)
    value = t["amount"] * px[t["pair"].split("/")[0]]["close"] * (1 - t["fee_close"])
    equity[held] += value[held] - cost
    equity[days >= closed] += t["profit_abs"]
    print(f"{t['pair']:9s} {t['open_date'][:10]} -> {t['close_date'][:10]}  {100 * t['profit_ratio']:+7.1f}%  {t['exit_reason']}")

total = START + sum(t["profit_abs"] for t in res["trades"])
assert abs(equity.iloc[-1] - total) < 1, (equity.iloc[-1], total)  # controlul calculului

hold = START * 0.6 + sum(START * 0.2 / (1 + FEE) / d["open"].iloc[0] * d["close"] for d in px.values())


def line(label, v):
    v = pd.concat([pd.Series([START]), v])
    dd = (1 - v / v.cummax()).max()
    print(f"{label:28s} profit {100 * (v.iloc[-1] / START - 1):+7.1f}%   scădere max {100 * dd:5.1f}%")
    return v.iloc[-1] / START - 1, dd


print(f"\nPerioada: {first:%Y-%m-%d} - {days[-1]:%Y-%m-%d}, {len(res['trades'])} tranzacții")
p, dd = line("Trend săptămânal", equity)
_, hdd = line("Cumpără și ține 40%", hold)
print(f"Prag scădere: {50 * hdd:.1f}%.  VERDICT: {'TRECE' if p > 0 and dd < hdd / 2 else 'NU TRECE'}")
for y in (2018, 2019, 2020):
    a, b = equity[equity.index.year == y], hold[hold.index.year == y]
    prev_a = equity[equity.index.year < y].iloc[-1] if (equity.index.year < y).any() else START
    prev_b = hold[hold.index.year < y].iloc[-1] if (hold.index.year < y).any() else START
    print(f"  {y}: trend {100 * (a.iloc[-1] / prev_a - 1):+.1f}%, cumpără și ține {100 * (b.iloc[-1] / prev_b - 1):+.1f}%")
