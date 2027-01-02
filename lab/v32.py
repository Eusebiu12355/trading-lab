"""V3.2: robotul își alege singur familiile, lunar, numai din trecut. Reguli: rapoarte/criterii_v32.md. Folosire: python3 lab/v32.py"""
import json
import warnings

import numpy as np
import pandas as pd

import v27 as V
import v29 as N
import v30 as X
import v31 as Y

warnings.filterwarnings("ignore")
A, B = "2022-01-01", X.B
SPANS = {"2022-26": (A, B), "2025-26": (X.MID2, B)}


def flow(m):
    d = pd.read_pickle(V.DATA / "flux.pkl")
    q, n, b = (d.pivot(index="ts", columns="sym", values=c).reindex(index=m.px.index, columns=m.px.columns) for c in ("qvol", "n", "buy"))
    mean = lambda x, k: x.where(q > 0).rolling(k, min_periods=int(k * .7)).mean()  # noqa: E731
    share, size = b / q.where(q > 0), q / n.where(n > 0)
    p1 = mean(share, 7) - mean(share, 60)
    top = m.rank <= 20
    place = lambda s: s.where(top & m.px.notna()).rank(axis=1, pct=True)  # noqa: E731
    return {"P1 presiune de cumpărare": V.spread(m, p1), "P2 tranzacții mai mari": V.spread(m, mean(size, 7) / mean(size, 60)),
            "P3 impuls confirmat": V.spread(m, place(m.px / m.px.shift(14) - 1) + place(p1))}


def choose(nets):
    """Zi x familie: True dacă familia e pornită luna asta, hotărât cu datele de până la sfârșitul lunii trecute."""
    sh = nets.rolling(365, min_periods=300).mean() / nets.rolling(365, min_periods=300).std() * X.DAY
    # poziția scrisă la închiderea zilei t se ține în t+1: ultima zi a lunii hotărăște luna următoare
    last = sh.index.is_month_end
    return (sh[last] > 0.5).reindex(sh.index).ffill().fillna(False).astype(bool)


def book(m, fam, on, cap=None):
    n = on.sum(axis=1).clip(lower=1)
    w = V.cap(sum(p.reindex(columns=m.px.columns).fillna(0).mul(scaled(m, p, n) * on[k], axis=0) for k, p in fam.items()))
    if cap:
        alts = ~w.columns.isin(V.MAJORS)
        w.loc[:, alts] = w.loc[:, alts].clip(-cap, cap)
    return w


def scaled(m, p, n):
    sd = V.run(p, m.ret, m.fund, m.cost).net.rolling(60, min_periods=30).std()
    return (0.20 / n ** 0.5 / X.DAY / sd.replace(0, np.nan)).clip(upper=1).fillna(0)


if __name__ == "__main__":
    m = V.Market(B)
    base = X.signals(m, False)
    fam = {**dict(zip(("T trend BTC ETH", "X puternice/slabe", "F finanțare"), base)), **Y.ideas(m), **flow(m)}
    nets = pd.DataFrame({k: V.run(p, m.ret, m.fund, m.cost).net for k, p in fam.items()})
    for k in list(fam)[-3:]:
        d = V.run(fam[k], m.ret, m.fund, m.cost)
        print(V.line(k + " 21-26", V.stats(d, "2021-01-01", B)), " ".join(f"{100 * v:+.0f}" for v in N.years(d).values()))
    on = choose(nets)
    print("familii pornite, pe ani (% din timp):")
    print((100 * on.loc[A:].groupby(on.loc[A:].index.year).mean()).round(0).astype(int).T.to_string())
    W = {"V2.9b": Y.book(m, base), "V3.2a": book(m, fam, on), "V3.2b": book(m, fam, on, 0.05)}
    out = {"pornite": {str(y): g.mean().to_dict() for y, g in on.loc[A:].groupby(on.loc[A:].index.year)}, "carti": {}}
    for n, w in W.items():
        d, x2 = V.run(w, m.ret, m.fund, m.cost), V.run(w, m.ret, m.fund, m.cost, 2.0)
        s = {k: V.stats(d, *p) for k, p in SPANS.items()}
        y = {k: v for k, v in N.years(d).items() if k >= "2022"}
        pnl = (w.shift(1) * (m.ret - m.fund.fillna(0))).loc[A:B].sum().nlargest(10)
        cut = V.stats(V.run(w.assign(**{c: 0.0 for c in pnl.index}), m.ret, m.fund, m.cost), A, B)["total"]
        lag = V.stats(V.run(w.shift(1).fillna(0), m.ret, m.fund, m.cost), A, B)["total"]
        u = V.usd(d, A, B)
        out["carti"][n] = {**s, "ani": y, "x2": V.stats(x2, A, B)["total"], "x2_2025-26": V.stats(x2, *SPANS["2025-26"])["total"], "fara_top10": cut, "intarziere": lag}
        for k in SPANS:
            print(V.line(f"{n} {k}", s[k]))
        print(f"   sold {u.sold.iloc[-1]:.0f} preț {u.pret.sum():+.0f} fin {u.finantare.sum():+.0f} cost {u.costuri.sum():.0f} | x2 {1000 * (1 + out['carti'][n]['x2']):.0f} |"
              f" o zi întârziere {1000 * (1 + lag):.0f} | fără top 10 {1000 * (1 + cut):.0f} | iul-dec {100 * V.stats(d, '2026-07-01', B)['total']:+.1f}% |", " ".join(f"{100 * v:+.0f}" for v in y.values()))
    b = out["carti"]["V2.9b"]
    for n in ("V3.2a", "V3.2b"):
        a = out["carti"][n]
        ok = all(a[k]["sharpe"] > b[k]["sharpe"] and a[k]["dd"] < b[k]["dd"] for k in SPANS) and a["x2"] > 0 and a["x2_2025-26"] > 0
        a["acceptata"] = bool(ok)
        print(n, "ACCEPTATĂ" if ok else "RESPINSĂ")
    (V.REP / "v32.json").write_text(json.dumps(out, indent=1, default=float))
