"""V2.9: combinații simple, numai cripto, fiecare familie cu media a 3 ferestre. Reguli: rapoarte/criterii_v29.md.

Folosire: python3 lab/v29.py   (are nevoie de datele din v27_date.py și v28_confirmare.py date)
"""
import json
import warnings

import pandas as pd

import v27 as V

warnings.filterwarnings("ignore")
V.DATA = V.DATA.parent / "binance_h2"
A, B = "2021-01-01", "2026-12-31"
COMBOS = ["T", "TC", "TX", "TF", "XF", "TXF", "TXC", "TXFC"]


def crypto(m):
    """Adevărat unde piața trăiește și în weekend; folosește doar trecutul."""
    wk = m.vol.index.dayofweek >= 5
    end = m.vol[wk].reindex(m.vol.index).rolling(56, min_periods=6).median()
    mid = m.vol[~wk].reindex(m.vol.index).rolling(56, min_periods=15).median()
    return end / mid >= 0.4


def families(m, mult=1.0):
    dv = m.vol.where(m.vol > 0).rolling(30, min_periods=30).mean()
    m.rank = dv.where(m.px.notna() & crypto(m)).rank(axis=1, ascending=False)
    w = {"T": sum(V.trend(m, n, 0, 1) for n in (20, 60, 120)) / 3,
         "X": sum(V.spread(m, m.px / m.px.shift(n) - 1) for n in (7, 14, 30)) / 3,
         "F": sum(V.spread(m, -m.fund.rolling(n).mean()) for n in (3, 7, 14)) / 3}
    out = {k: V.run(x, m.ret, m.fund, m.cost, mult) for k, x in w.items()}
    out["C"] = V.result(m, "C", 7, mult)
    return out


def years(d):
    r = d.net.loc[A:B]
    return {str(y): float((1 + g).prod() - 1) for y, g in r.groupby(r.index.year)}


if __name__ == "__main__":
    m = V.Market(B)
    P, P2 = families(m), families(m, 2.0)
    res = {}
    for c in COMBOS:
        d = V.combine({k: P[k] for k in c})
        s, y = V.stats(d, A, B), years(d)
        res[c] = {"ani": y, **s, "costuri_x2": V.stats(V.combine({k: P2[k] for k in c}), A, B)["total"]}
        print(V.line("+".join(c), s), "| x2", f"{res[c]['costuri_x2']:+.0%} |", " ".join(f"{100 * v:+.0f}" for v in y.values()))
    ok = [c for c in COMBOS if sum(v > 0 for v in res[c]["ani"].values()) >= 5]
    best = max(ok, key=lambda c: res[c]["sharpe"]) if ok else None
    print("alese posibile:", ok, "-> V2.9 =", best)
    V.REP.joinpath("v29.json").write_text(json.dumps({"aleasa": best, "combinatii": res}, indent=1, default=float))
    if best:
        V.usd(V.combine({k: P[k] for k in best}), A, B).round(4).to_csv(V.REP / "v29_cont.csv", index_label="zi")
