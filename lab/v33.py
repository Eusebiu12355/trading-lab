"""V3.3: V2.9b plus trend pe acțiuni, aur, obligațiuni. Reguli: rapoarte/criterii_v33.md.

Folosire: python3 lab/v33.py date | alege | confirma
"""
import json
import sys
import time
import urllib.request
import warnings

import numpy as np
import pandas as pd

import v27 as V

warnings.filterwarnings("ignore")
ETF = "SPY QQQ EFA EEM TLT IEF GLD SLV DBC VNQ".split()
F = V.DATA.parent / "etf.pkl"
COST, OLD, NEW = 0.0010, ("2007-01-01", "2018-12-31"), ("2019-01-01", "2026-12-31")


def data():
    out = {}
    for s in ETF:
        u = f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?period1=1136073600&period2=1798934400&interval=1d&events=div,split"
        r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=30))["chart"]["result"][0]
        i = (pd.to_datetime(r["timestamp"], unit="s") - pd.Timedelta(hours=5)).normalize()
        out[s] = pd.Series(r["indicators"]["adjclose"][0]["adjclose"], index=i, dtype=float)
        time.sleep(1)
    d = pd.DataFrame(out).sort_index()
    d.to_pickle(F)
    print(pd.DataFrame({"de la": d.apply(lambda x: x.first_valid_index().date()), "pana la": d.apply(lambda x: x.last_valid_index().date()),
                        "zile": d.count(), "goluri": [int(d[c].loc[d[c].first_valid_index():].isna().sum()) for c in d], "max_abs_zi": d.pct_change().abs().max().round(3)}).to_string())


def sleeves(px):
    r = px.pct_change()
    up = sum((px > px.shift(n)).astype(float).where(px.shift(n).notna(), 0) for n in (60, 120, 250)) / 3
    sd = r.rolling(60, min_periods=50).std()
    e1 = V.cap(up * (0.10 / 252 ** 0.5 / sd / len(ETF) ** 0.5).clip(upper=0.30).fillna(0))
    mom = sum(px / px.shift(n) - 1 for n in (60, 120, 250)) / 3
    e2 = ((mom.rank(axis=1, ascending=False) <= 3) & (mom > 0)) / 3.0
    week = px.index.to_series().dt.isocalendar().week
    friday = (week != week.shift(-1)).values                # ultima ședință a săptămânii (o știi din calendar)
    hold = lambda w: w[friday].reindex(w.index).ffill().fillna(0).shift(1).fillna(0)  # noqa: E731
    return {"E1 trend": hold(e1), "E2 rotație": hold(e2)}


def net(px, w, mult=1.0, lag=0):
    c = pd.Series(COST, index=px.columns)
    return V.run(w.shift(lag).fillna(0), px.pct_change(), px * 0, c, mult)


def stat(d, a, b):
    """Ca V.stats, dar Sharpe pe zile de bursă; %/zi pe zile calendaristice."""
    s, x = V.stats(d, a, b), d.net.loc[a:b]
    s["sharpe"] = x.mean() / x.std() * 252 ** 0.5
    s["zi"] = (1 + s["total"]) ** (1 / ((pd.Timestamp(b) - pd.Timestamp(a)).days + 1)) - 1
    return s


def show(n, s):
    print(f"{n:30} {100 * s['zi']:+.3f}%/zi tot {100 * s['total']:+6.0f}% DD {100 * s['dd']:4.1f}% Sh {s['sharpe']:+.2f} expunere {s['expunere']:.2f}")


def mix(a, b):
    """Jumătate-jumătate, egalizat în prima zi a lunii; mutarea banilor costă 0,1%."""
    x = pd.concat([a, b], axis=1).fillna(0).values
    day, p, out = a.index.day, np.array([0.5, 0.5]), []
    for i in range(len(x)):
        fee = 0.0
        if day[i] == 1:
            fee = np.abs(p - 0.5).sum() * 0.001
            p = np.array([0.5, 0.5])
        g = (p * x[i]).sum()
        out.append(g - fee)
        p = p * (1 + x[i]) / (1 + g)
    return pd.DataFrame({"net": out}, index=a.index)


def simple(r, a, b):
    r = r.loc[a:b]
    e = (1 + r).cumprod()
    return {"total": e.iloc[-1] - 1, "zi": e.iloc[-1] ** (1 / len(r)) - 1, "dd": (1 - e / e.cummax().clip(lower=1)).max(),
            "sharpe": r.mean() / r.std() * 365 ** 0.5, "ani": {str(y): (1 + g).prod() - 1 for y, g in r.groupby(r.index.year)}}


def choose(px):
    px = px.loc[:OLD[1]]
    s = {n: stat(net(px, w), *OLD) for n, w in sleeves(px).items()}
    for n, x in s.items():
        show(n + " 2007-18", x)
    return max(s, key=lambda n: s[n]["sharpe"]), s


if __name__ == "__main__":
    what = "".join(sys.argv[1:])
    if what == "date":
        sys.exit(data())
    px = pd.read_pickle(F).ffill()
    best, old = choose(px)
    print("aleasă:", best)
    if what != "confirma":
        sys.exit()
    W = sleeves(px)
    for n, w in W.items():
        show(n + " 2019-26", stat(net(px, w), *NEW))
    w = W[best]
    s, s2, sl = (stat(net(px, w, *k), *NEW) for k in ((1.0,), (2.0,), (1.0, 5)))
    show("  costuri x2", s2), show("  o săptămână întârziere", sl), show("  doar ții SPY", stat(net(px, px * 0 + (px.columns == "SPY")), *NEW))
    good = s["sharpe"] > 0.5 and s["total"] > 0 and s2["total"] > 0
    print("partea clasică", "TRECE" if good else "NU TRECE")
    import v30 as X
    import v31 as Y
    m = V.Market(X.B)
    c = V.run(Y.book(m, X.signals(m, False)), m.ret, m.fund, m.cost).net.loc["2021":]
    e = net(px, w).net.reindex(c.index).fillna(0)
    both = mix(c, e).net
    print("corelație pe săptămâni:", round(c.resample("W").sum().corr(e.resample("W").sum()), 2))
    out = {"aleasa": best, "trece": bool(good), "2007-18": old, "2019-26": s, "carti": {}}
    R = {"V2.9b": c, "clasic": e, "V3.3": both}
    lev = next((k for k in np.arange(3, 1, -0.05) if simple(both * k, "2021", X.B)["dd"] <= simple(c, "2021", X.B)["dd"]), 1)
    R[f"V3.3 levier {lev:.2f}"] = both * lev
    for n, r in R.items():
        out["carti"][n] = {k: simple(r, a, X.B) for k, a in (("tot", "2021-01-01"), ("2025-26", "2025-01-01"), ("iul-dec", "2026-07-01"))}
        t, l, h = out["carti"][n].values()
        print(f"{n:18} sold {1000 * (1 + t['total']):6.0f} {100 * t['zi']:.3f}%/zi DD {100 * t['dd']:.1f}% Sh {t['sharpe']:.2f} | 25-26 {100 * l['zi']:+.3f}%/zi DD {100 * l['dd']:.1f}% Sh {l['sharpe']:.2f} | iul-dec {100 * h['total']:+.1f}% |",
              " ".join(f"{100 * v:+.0f}" for v in t["ani"].values()))
    a, b = out["carti"]["V3.3"], out["carti"]["V2.9b"]
    ok = good and all(a[k]["sharpe"] > b[k]["sharpe"] and a[k]["dd"] < b[k]["dd"] for k in ("tot", "2025-26"))
    out["acceptata"] = bool(ok)
    print("V3.3", "ACCEPTATĂ" if ok else "RESPINSĂ")
    (V.REP / "v33.json").write_text(json.dumps(out, indent=1, default=float))
