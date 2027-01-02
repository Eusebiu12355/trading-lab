"""V3.1: 12 idei noi peste V2.9b, comparate cu norocul. Reguli: rapoarte/criterii_v31.md. Folosire: python3 lab/v31.py"""
import json
import warnings

import numpy as np
import pandas as pd

import v27 as V
import v29 as N
import v30 as X

warnings.filterwarnings("ignore")
A, MID, MID2, B = X.A, X.MID, X.MID2, X.B


def ideas(m):
    px, r, v = m.px, m.ret, m.vol.where(m.vol > 0)
    btc = r["BTCUSDT"]
    beta = r.rolling(60, min_periods=40).cov(btc).div(btc.rolling(60, min_periods=40).var(), axis=0)
    rest = r.sub(beta.shift(1).mul(btc, axis=0))
    age = px.notna().cumsum().where(px.notna())
    sp = lambda s: V.spread(m, s)  # noqa: E731
    flat = lambda on: on.astype(float).div(on.sum(axis=1).replace(0, np.nan), axis=0).fillna(0) * 0.5  # noqa: E731
    young = -flat((m.rank <= 50) & (age >= 30) & (age <= 180))
    young[V.MAJORS] += np.outer(young.abs().sum(axis=1) / 2, [1, 1])
    alts = -flat((m.rank <= 20) & (m.rank > 2) & ~px.columns.isin(V.MAJORS))
    alts["BTCUSDT"] += 0.5
    return {"L volatilitate mică": sp(-m.sd), "M contra loteriei": sp(-r.rolling(14).max()),
            "S contra exploziei de volum": sp(-v.rolling(7).mean() / v.rolling(60, min_periods=40).mean()),
            "B impuls fără BTC": sp(rest.rolling(30, min_periods=25).sum()), "H aproape de maxim": sp(px / px.rolling(120, min_periods=90).max()),
            "K contra asimetriei": sp(-r.rolling(60, min_periods=40).skew()),
            "FC finanțare în scădere": sp(m.fund.rolling(14).mean() - m.fund.rolling(3).mean()), "A vechi contra noi": sp(age),
            "N contra listărilor noi": young, "BA Bitcoin contra restului": alts, "XL inversare lungă": sp(-px / px.shift(120)),
            "XV impuls/volatilitate": sp((px / px.shift(30) - 1) / m.sd)}


def luck(m, n=120, tries=12):
    """Sharpe 2021-2024 al unor clasamente la întâmplare care se schimbă lent (medie pe 14 zile)."""
    rng, out = np.random.default_rng(31), []
    cols = m.px.columns[(m.rank <= 20).any()]
    ret, fund = m.ret[cols], m.fund[cols]
    for _ in range(n):
        s = pd.DataFrame(rng.normal(size=(len(m.px), len(cols))), index=m.px.index, columns=cols).rolling(14).mean()
        x = s.where((m.rank[cols] <= 20) & m.px[cols].notna())
        w = ((x.rank(axis=1, ascending=False) <= 5) * 1.0 - (x.rank(axis=1) <= 5) * 1.0) * 0.1
        out.append(V.stats(V.run(w.where(x.count(axis=1) >= 10, 0.0), ret, fund, m.cost), A, MID)["sharpe"])
    out = np.array(out)
    return out, np.quantile(rng.choice(out, (20000, tries)).max(1), 0.95)


def book(m, parts):
    k = 0.20 / len(parts) ** 0.5
    return V.cap(sum(p.reindex(columns=m.px.columns).fillna(0).mul(X.scale(m, p, k), axis=0) for p in parts))


if __name__ == "__main__":
    m = V.Market(B)
    base = X.signals(m, False)                               # pune și universul numai cripto în m.rank
    I, rows, keep = ideas(m), {}, []
    for n, w in I.items():
        d = V.run(w, m.ret, m.fund, m.cost)
        a, b, y = V.stats(d, A, MID), V.stats(d, MID2, B), N.years(d)
        ok = a["sharpe"] > 0.7 and sum(y[str(k)] > 0 for k in range(2021, 2025)) >= 3
        keep += [n] if ok else []
        rows[n] = {"2021-24": a, "2025-26": b, "ani": y, "intra": bool(ok)}
        print(f"{n:30} 21-24 {100 * a['zi']:+.3f}%/zi Sh {a['sharpe']:+.2f} DD {100 * a['dd']:3.0f}% | 25-26 {100 * b['zi']:+.3f}%/zi Sh {b['sharpe']:+.2f} |",
              " ".join(f"{100 * v:+.0f}" for v in y.values()), "| INTRĂ" if ok else "")
    lot, bar = luck(m)
    print(f"noroc: mediana {np.median(lot):+.2f}, cea mai bună din 12, prag 95%: {bar:.2f}; trec pragul:", [n for n in I if rows[n]["2021-24"]["sharpe"] > bar])
    out = {"idei": rows, "intra": keep, "prag_noroc": bar, "carti": {}}
    W = {"V2.9b": book(m, base)}
    if keep:
        W["V3.1"] = book(m, base + [I[n] for n in keep])
    for n, w in W.items():
        d, d2 = V.run(w, m.ret, m.fund, m.cost), V.run(w, m.ret, m.fund, m.cost, 2.0)
        s = {k: V.stats(d, *p) for k, p in (("2021-24", (A, MID)), ("2025-26", (MID2, B)), ("tot", (A, B)))}
        s["x2_2025-26"], s["ani"], s["iul_dec_26"] = V.stats(d2, MID2, B)["total"], N.years(d), V.stats(d, "2026-07-01", B)["total"]
        out["carti"][n] = s
        for k in ("2021-24", "2025-26", "tot"):
            print(V.line(f"{n} {k}", s[k]))
        print("  sold", round(1000 * (1 + s["tot"]["total"])), "taxe", round(V.usd(d, A, B).costuri.sum()), "x2 25-26", f"{s['x2_2025-26']:+.1%}", "iul-dec", f"{s['iul_dec_26']:+.1%}",
              " ".join(f"{100 * v:+.0f}" for v in s["ani"].values()))
    if keep:
        a, b = out["carti"]["V3.1"], out["carti"]["V2.9b"]
        ok = a["2025-26"]["sharpe"] > b["2025-26"]["sharpe"] and a["2025-26"]["dd"] < b["2025-26"]["dd"] and a["x2_2025-26"] > 0
        out["acceptata"] = bool(ok)
        print("V3.1", "ACCEPTATĂ" if ok else "RESPINSĂ")
    (V.REP / "v31.json").write_text(json.dumps(out, indent=1, default=float))
