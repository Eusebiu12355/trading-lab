"""V3.5: V2.9b plus acțiuni americane cu frână. Reguli: rapoarte/criterii_v35.md. Folosire: python3 lab/v35.py"""
import json
import urllib.request
import warnings

import pandas as pd

import v27 as V
import v33 as Z

warnings.filterwarnings("ignore")
F = V.DATA.parent / "indici.pkl"
OLD, UNSEEN = Z.OLD, ("1987-01-01", "2005-12-31")


def index_data():
    if not F.exists():
        out = {}
        for s in ("%5EGSPC", "%5ENDX"):
            u = f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?period1=473385600&period2=1167609600&interval=1d"
            r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=30))["chart"]["result"][0]
            i = (pd.to_datetime(r["timestamp"], unit="s") - pd.Timedelta(hours=5)).normalize()
            out[s[3:]] = pd.Series(r["indicators"]["quote"][0]["close"], index=i, dtype=float)
        pd.DataFrame(out).sort_index().to_pickle(F)
    d = pd.read_pickle(F)
    print("indici:", d.apply(lambda x: str(x.first_valid_index().date())).to_dict(), "goluri după start", d.loc["1986-01-01":].isna().sum().to_dict())
    return d.ffill()


def sleeves(px):
    sd = px.pct_change(fill_method=None).rolling(60, min_periods=50).std()
    s1 = (0.15 / 252 ** 0.5 / sd).clip(upper=1).fillna(0) * 0.5
    s2 = s1 * (px > px.rolling(200, min_periods=200).mean())
    week = px.index.to_series().dt.isocalendar().week
    friday = (week != week.shift(-1)).values
    hold = lambda w: w[friday].reindex(w.index).ffill().fillna(0).shift(1).fillna(0)  # noqa: E731
    return {"S1 frână": hold(s1), "S2 frână și medie 200": hold(s2)}


if __name__ == "__main__":
    etf = pd.read_pickle(Z.F).ffill()
    px = etf[["SPY", "QQQ"]]
    a = {n: Z.stat(Z.net(px.loc[:OLD[1]], w), *OLD) for n, w in sleeves(px.loc[:OLD[1]]).items()}
    for n, s in a.items():
        Z.show(n + " 2007-18", s)
    best = max(a, key=lambda n: a[n]["sharpe"])
    print("aleasă:", best)
    ix = index_data()
    w = sleeves(ix)[best]
    s, s2 = Z.stat(Z.net(ix, w), *UNSEEN), Z.stat(Z.net(ix, w, 2.0), *UNSEEN)
    Z.show(best + " 1987-2005", s), Z.show("  costuri x2", s2), Z.show("  doar ții indicii", Z.stat(Z.net(ix, ix * 0 + 0.5), *UNSEEN))
    good = s["sharpe"] > 0.5 and s2["total"] > 0 and s["dd"] < 0.35
    print("partea clasică", "TRECE" if good else "NU TRECE")
    e5 = Z.net(px, sleeves(px)[best])
    Z.show(best + " 2019-26 (văzut)", Z.stat(e5, *Z.NEW))
    import v30 as X
    import v31 as Y
    m = V.Market(X.B)
    c = V.run(Y.book(m, X.signals(m, False)), m.ret, m.fund, m.cost).net.loc["2021":]
    fit = lambda x: x.reindex(c.index).fillna(0)  # noqa: E731
    R = {"V2.9b": c, "V3.3": Z.mix(c, fit(Z.net(etf, Z.sleeves(etf)["E1 trend"]).net)).net, "V3.5": Z.mix(c, fit(e5.net)).net, "doar acțiuni": fit(e5.net)}
    out = {"aleasa": best, "trece": bool(good), "1987-2005": s, "carti": {}}
    for n, r in R.items():
        out["carti"][n] = {k: Z.simple(r, f, X.B) for k, f in (("tot", "2021-01-01"), ("2025-26", "2025-01-01"), ("iul-dec", "2026-07-01"))}
        t, l, h = out["carti"][n].values()
        print(f"{n:14} sold {1000 * (1 + t['total']):6.0f} {100 * t['zi']:.3f}%/zi DD {100 * t['dd']:.1f}% Sh {t['sharpe']:.2f} | 25-26 {100 * l['zi']:+.3f}%/zi DD {100 * l['dd']:.1f}% Sh {l['sharpe']:.2f} | iul-dec {100 * h['total']:+.1f}% |",
              " ".join(f"{100 * v:+.0f}" for v in t["ani"].values()))
    k = out["carti"]
    ok = good and all(k["V3.5"][p]["zi"] > k["V3.3"][p]["zi"] and k["V3.5"][p]["sharpe"] >= k["V3.3"][p]["sharpe"] and k["V3.5"][p]["dd"] < k["V2.9b"][p]["dd"] for p in ("tot", "2025-26"))
    out["acceptata"] = bool(ok)
    print("V3.5", "ACCEPTATĂ" if ok else "RESPINSĂ")
    (V.REP / "v35.json").write_text(json.dumps(out, indent=1, default=float))
