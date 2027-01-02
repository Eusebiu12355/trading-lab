"""V3.0: semnalele V2.9 într-o singură carte, cu mai puține taxe și risc ținut sub control. Reguli: rapoarte/criterii_v30.md.

Folosire: python3 lab/v30.py
"""
import json
import warnings

import numpy as np
import pandas as pd

import v27 as V
import v29 as N

warnings.filterwarnings("ignore")
A, MID, MID2, B = "2021-01-01", "2024-12-31", "2025-01-01", N.B
DAY = 365 ** 0.5
STEPS = ["A", "AB", "ABC", "ABCD"]


def signals(m, inverse):
    dv = m.vol.where(m.vol > 0).rolling(30, min_periods=30).mean()
    m.rank = dv.where(m.px.notna() & N.crypto(m)).rank(axis=1, ascending=False)

    def sp(score):
        w = V.spread(m, score)
        if not inverse:
            return w
        x = w / m.sd.clip(lower=0.01)
        side = lambda s: s.div(s.abs().sum(axis=1).replace(0, np.nan), axis=0).fillna(0) * 0.5  # noqa: E731
        return side(x.clip(lower=0)) + side(x.clip(upper=0))
    return [sum(V.trend(m, n, 0, 1) for n in (20, 60, 120)) / 3,
            sum(sp(m.px / m.px.shift(n) - 1) for n in (7, 14, 30)) / 3,
            sum(sp(-m.fund.rolling(n).mean()) for n in (3, 7, 14)) / 3]


def scale(m, w, vol):
    sd = V.run(w, m.ret, m.fund, m.cost).net.rolling(60, min_periods=30).std()
    return (vol / DAY / sd.replace(0, np.nan)).clip(upper=1).fillna(0)


def band(m, w, b=0.01):
    """Ține poziția (lăsată să crească odată cu prețul) până când ținta diferă cu peste `b` din cont."""
    T, r, out = w.values, m.ret.reindex(columns=w.columns).fillna(0).values, np.zeros(w.shape)
    p = np.zeros(T.shape[1])
    for i in range(len(T)):
        g = (p * r[i]).sum()
        p = p * (1 + r[i]) / (1 + g)
        p = np.where((np.abs(T[i] - p) > b) | (T[i] == 0), T[i], p)
        s = np.abs(p).sum()
        p = p / s if s > 1 else p
        out[i] = p
    return pd.DataFrame(out, index=w.index, columns=w.columns)


def book(m, step):
    parts = signals(m, "C" in step)
    w = V.cap(sum(p.reindex(columns=m.px.columns).fillna(0).mul(scale(m, p, 0.20 / 3 ** 0.5), axis=0) for p in parts))
    if "D" in step:
        w = w.mul(scale(m, w, 0.20), axis=0)
    return band(m, w) if "B" in step else w


def levered(m, w, lev):
    """Levier cu verificarea lichidării în interiorul zilei."""
    d = V.run(w * lev, m.ret, m.fund, m.cost)
    z = pd.read_pickle(V.DATA / "zile.pkl")
    hi, lo = (z.pivot(index="ts", columns="sym", values=c).reindex(index=m.px.index, columns=w.columns) for c in ("high", "low"))
    prev, held = m.px.shift(1), (w * lev).shift(1).fillna(0)
    worst = (held.clip(lower=0) * (lo / prev - 1).fillna(0) + held.clip(upper=0) * (hi / prev - 1).fillna(0)).sum(axis=1)
    dead = (1 + worst < 0.05 * held.abs().sum(axis=1)).loc[A:]
    return d, (dead.idxmax() if dead.any() else None), worst.loc[A:].min()


if __name__ == "__main__":
    m = V.Market(B)
    base = V.combine({k: p for k, p in N.families(m).items() if k in "TXF"})
    W = {s: book(m, s) for s in STEPS}
    R = {"V2.9": base, **{s: V.run(w, m.ret, m.fund, m.cost) for s, w in W.items()}}
    early = {k: V.stats(d, A, MID) for k, d in R.items()}
    for k, s in early.items():
        print(V.line(k + " 2021-24", s))
    best = max(early, key=lambda k: early[k]["sharpe"])
    print("aleasă:", best)
    late = {k: V.stats(d, MID2, B) for k, d in R.items()}
    for k, s in late.items():
        print(V.line(k + " 2025-26", s))
    ok = best != "V2.9" and late[best]["sharpe"] > late["V2.9"]["sharpe"] and late[best]["dd"] < late["V2.9"]["dd"]
    print("V3.0", "ACCEPTATĂ" if ok else "RESPINSĂ")
    out = {"aleasa": best, "acceptata": bool(ok), "2021-24": early, "2025-26": late, "tot": {}}
    for k, d in R.items():
        s, y, c = V.stats(d, A, B), N.years(d), V.usd(d, A, B)
        out["tot"][k] = {**s, "ani": y}
        print(V.line(k + " tot", s), f"| sold {c.sold.iloc[-1]:.0f} preț {c.pret.sum():+.0f} fin {c.finantare.sum():+.0f} cost {c.costuri.sum():.0f} |",
              " ".join(f"{100 * v:+.0f}" for v in y.values()), "| iul-dec 26", f"{100 * V.stats(d, '2026-07-01', B)['total']:+.1f}")
    if best != "V2.9":
        two = V.stats(V.run(W[best], m.ret, m.fund, m.cost, 2.0), A, B)
        lag = V.stats(V.run(W[best].shift(1).fillna(0), m.ret, m.fund, m.cost), A, B)
        print(V.line("costuri x2", two), "\n" + V.line("o zi întârziere", lag))
        for lev in (1.0, 1.5, 2.0, 3.0):
            d, dead, worst = levered(m, W[best], lev)
            s = V.stats(d, A, B)
            out.setdefault("levier", {})[lev] = {**s, "lichidat": str(dead), "cea_mai_rea_zi": worst}
            print(V.line(f"levier {lev}", s), f"| sold {1000 * (1 + s['total']):.0f} | cel mai rău moment al zilei {100 * worst:.0f}% | lichidat: {dead}")
        V.usd(R[best], A, B).round(4).to_csv(V.REP / "v30_cont.csv", index_label="zi")
    (V.REP / "v30.json").write_text(json.dumps(out, indent=1, default=float))
