"""Rezumă backtesturile, verifică limitele de risc în tranzacții și calculează reperele."""

import glob
import json
import sys
import zipfile
from datetime import datetime
from pathlib import Path

import pandas as pd

UD = Path("/freqtrade/user_data")
RES = UD / (sys.argv[1] if len(sys.argv) > 1 else "backtest_results")
sys.path.insert(0, str(UD / "strategies"))
import risk  # noqa: E402

FEE, START = 0.0025, 1000.0
SETS = {"eur": ("EUR", "2024-08-01", "2026-01-01"), "usdt": ("USDT", "2021-01-01", "2024-08-01"),
        "val": ("EUR", "2026-01-01", "2026-07-01")}


def load(d: Path):
    z = zipfile.ZipFile(glob.glob(str(d / "*.zip"))[0])
    main = next(n for n in z.namelist() if n.endswith(".json") and not n.endswith("_config.json"))
    res = next(iter(json.loads(z.read(main))["strategy"].values()))
    wallet = next((n for n in z.namelist() if n.endswith("_wallet.feather")), None)
    return res, pd.read_feather(z.open(wallet)) if wallet else None


def max_dd(v: pd.Series) -> float:
    return float((1 - v / v.cummax()).max())


def check_limits(trades: list) -> dict:
    """Refăcut independent din lista de tranzacții."""
    events = []
    for t in trades:
        events.append((pd.Timestamp(t["open_date"]), 1, t))
        events.append((pd.Timestamp(t["close_date"]), 0, t))
    # La aceeași oră: închiderile vechi, apoi intrările, apoi închiderile din aceeași lumânare.
    events.sort(key=lambda e: (e[0], 0 if e[1] == 0 and e[2]["open_date"] != e[2]["close_date"] else 1, -e[1]))
    open_n = max_open = day_breaks = 0
    equity, day, day_start, day_pnl, max_share = START, None, START, 0.0, 0.0
    pause = stop = None
    peak = START
    for when, is_open, t in events:
        if when.date() != day:
            day, day_start, day_pnl = when.date(), equity, 0.0
        if is_open:
            open_n += 1
            max_open = max(max_open, open_n)
            max_share = max(max_share, t["stake_amount"] / equity)
            day_breaks += day_pnl <= -risk.DAILY_LOSS * day_start
        else:
            open_n -= 1
            equity += t["profit_abs"]
            day_pnl += t["profit_abs"]
            peak = max(peak, equity)
            dd = 1 - equity / peak
            pause = pause or (when.date() if dd >= risk.PAUSE_DD else None)
            stop = stop or (when.date() if dd >= risk.STOP_DD else None)
    return {"max_deschise": max_open, "poz_max": max_share, "intrari_peste_limita_zi": int(day_breaks),
            "pauza10": str(pause or "-"), "oprire15": str(stop or "-"),
            "cea_mai_rea": min((t["profit_ratio"] for t in trades), default=0)}


def against_trend(trades: list, key: str) -> int:
    """Intrări făcute deși ultima zi închisă era sub media de 200 de zile (refăcut independent)."""
    bad, cache = 0, {}
    for t in trades:
        if t["pair"] not in cache:
            d = pd.read_feather(UD / "data" / "lucru" / f"{t['pair'].replace('/', '_')}-1d.feather").set_index("date")["close"]
            cache[t["pair"]] = d > d.rolling(200).mean()
        # la momentul intrării, ultima zi închisă este cea dinaintea zilei intrării (și la 00:00)
        last_day = pd.Timestamp(t["open_date"]).floor("D") - pd.Timedelta("1D")
        bad += not cache[t["pair"]][:last_day].iloc[-1]
    return int(bad)


def benchmarks(key: str, start: str) -> dict:
    stake, _, end = SETS[key]
    a, b = pd.Timestamp(start, tz="UTC"), pd.Timestamp(end, tz="UTC")
    px = pd.DataFrame({c: pd.read_feather(UD / "data" / "lucru" / f"{c}_{stake}-1h.feather")
                      .set_index("date")["close"] for c in ("BTC", "ETH")})
    px = px[(px.index >= a) & (px.index < b)]
    units = (START / 2) * (1 - FEE) / px.iloc[0]
    hold = (px * units).sum(axis=1)
    half = START / 2 + hold / 2
    months = px.index.to_series().groupby([px.index.year, px.index.month]).first()
    bought = pd.DataFrame(0.0, index=px.index, columns=px.columns)
    spent = pd.Series(0.0, index=px.index)
    part = START / len(months)
    for when in months:
        bought.loc[when] = (part / 2) * (1 - FEE) / px.loc[when]
        spent.loc[when] = part
    dca = START - spent.cumsum() + (bought.cumsum() * px).sum(axis=1)
    return {n: (v.iloc[-1] / START - 1, max_dd(pd.concat([pd.Series([START]), v])))
            for n, v in (("Cumpără și ține (100%)", hold), ("Cumpără și ține (50%)", half), ("DCA lunar", dca))}


def main() -> None:
    rows, checks, starts = [], [], {}
    for d in sorted(RES.iterdir()):
        if not d.is_dir():
            continue
        if not glob.glob(str(d / "*.zip")):
            print("LIPSA", d.name)
            continue
        strat, tf, key, cost = d.name.split("-")
        res, wallet = load(d)
        starts.setdefault(key, []).append(res["backtest_start"])
        tr = res["trades"]
        wins = [t for t in tr if t["profit_abs"] > 0]
        col = None if wallet is None else next((c for c in ("total_quote", "balance", "total") if c in wallet), None)
        rows.append({"strategie": strat, "tf": tf, "set": key, "cost": cost, "nr": len(tr),
                     "profit": res["profit_total"], "scadere": res["max_drawdown_account"],
                     "castig%": len(wins) / len(tr) if tr else 0, "pf": res["profit_factor"],
                     "stop%": sum(t["exit_reason"] == "stop_loss" for t in tr) / len(tr) if tr else 0})
        if cost == "baza":
            checks.append({"rulare": f"{strat} {tf} {key}", **check_limits(tr)})
            if RES.name.endswith("trend"):
                checks[-1]["contra_trend"] = against_trend(tr, key)
    pct = lambda x: f"{100 * x:+.1f}" if x < 0 else f"{100 * x:.1f}"
    t = pd.DataFrame(rows)
    for c in ("profit", "scadere", "castig%", "stop%"):
        t[c] = t[c].map(pct)
    t["pf"] = t["pf"].round(2)
    print(t.to_string(index=False))
    c = pd.DataFrame(checks)
    c["poz_max"] = c["poz_max"].map(pct)
    c["cea_mai_rea"] = c["cea_mai_rea"].map(pct)
    print("\nVerificarea limitelor (cost de bază):\n" + c.to_string(index=False))
    print("\nRepere (cost 0,25% la cumpărare):")
    bench = {}
    for key, s in starts.items():
        start = min(s)
        bench[key] = benchmarks(key, start)
        for n, (p, dd) in bench[key].items():
            print(f"  {key} {n:24s} profit {100 * p:+7.1f}%  scădere max {100 * dd:5.1f}%   (din {start[:10]})")
    (RES / "sumar.json").write_text(json.dumps({"rulari": rows, "repere": bench}))


if __name__ == "__main__":
    main()
