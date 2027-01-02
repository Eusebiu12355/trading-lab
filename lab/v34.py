"""V3.4: cât economisesc ordinele la preț fix? Reguli: rapoarte/criterii_v34.md. Folosire: python3 lab/v34.py"""
import json
import warnings

import numpy as np
import pandas as pd

import v27 as V
import v29b as R
import v30 as X
import v31 as Y

warnings.filterwarnings("ignore")
MAKER, THROUGH, WAITS = 0.0002, 0.0005, (1, 3, 8)
F = V.DATA / "ordine5m.pkl"


def orders(m, w):
    """(zi a execuției, monedă, partea, mărimea) pentru zilele trase la sorți; decizia zilei t se execută în t+1."""
    r = m.ret.reindex(columns=w.columns).fillna(0)
    held = w.shift(1).fillna(0)
    move = w - (held * (1 + r)).div(1 + (held * r).sum(axis=1), axis=0)
    days = w.loc["2021-01-01":"2026-12-30"].index
    pick = np.random.default_rng(34).choice(len(days), 300, replace=False)
    rows = []
    for k, i in enumerate(pick):
        x = move.loc[days[i]]
        rows += [(k, (days[i] + pd.Timedelta(days=1)).strftime("%Y-%m-%d"), s, np.sign(v), abs(v)) for s, v in x[x.abs() > 1e-3].items()]
    return rows


def prices(job):
    _, day, s, _, _ = job
    d = R.table(f"{R.UM}daily/klines/{s}/5m/{s}-5m-{day}.zip", [0, 1, 2, 3, 4])
    if d is None or len(d) < 288:
        return None
    return d.iloc[144:, 1:].values                          # de la 12:00: deschis, maxim, minim, închis


def measure(job, x, wait):
    """Costul total față de prețul de la 12:00, în fracții din mărimea ordinului, și dacă s-a executat la limită."""
    side, s, p = job[3], job[2], x[0, 0]
    bars = x[: wait * 12]
    hit = (bars[:, 2].min() <= p * (1 - THROUGH)) if side > 0 else (bars[:, 1].max() >= p * (1 + THROUGH))
    return (MAKER, True) if hit else (side * (bars[-1, 3] / p - 1) + R.cost(s), False)


if __name__ == "__main__":
    m = V.Market(X.B)
    w = Y.book(m, X.signals(m, False))
    jobs = orders(m, w)
    if F.exists():
        got = pd.read_pickle(F)
    else:
        got = R.many(prices, jobs)
        pd.to_pickle(got, F)
    jobs = [j for j in jobs if got.get(j) is not None]
    print("ordine:", len(jobs), "din", len(got), "| zile", len({j[0] for j in jobs}))
    d = pd.DataFrame([{"k": j[0], "s": j[2], "big": j[2] in V.MAJORS, "q": j[4], "acum": R.cost(j[2]), **{f"c{h}": measure(j, got[j], h)[0] for h in WAITS},
                       **{f"h{h}": measure(j, got[j], h)[1] for h in WAITS}} for j in jobs])
    avg = lambda z, c: (z[c] * z.q).sum() / z.q.sum()  # noqa: E731
    half = {"alegere": d[d.k < 150], "confirmare": d[d.k >= 150]}
    z = half["alegere"]
    for h in WAITS:
        print(f"alegere, {h} ore: cost {100 * avg(z, f'c{h}'):.4f}% față de {100 * avg(z, 'acum'):.4f}%, executate la limită {avg(z.assign(x=z[f'h{h}'] * 1.0), 'x'):.0%}")
    best = min(WAITS, key=lambda h: avg(z, f"c{h}"))
    z = half["confirmare"].assign(gain=lambda t: (t.acum - t[f"c{best}"]) * t.q)
    g, q = z.groupby("k").gain.sum().values, z.groupby("k").q.sum().values
    rng = np.random.default_rng(1)
    boot = [g[i].sum() / q[i].sum() for i in (rng.integers(0, len(g), len(g)) for _ in range(5000))]
    save, lo, hi = g.sum() / q.sum(), *np.quantile(boot, [0.05, 0.95])
    ok = save > 0.0002 and lo > 0
    print(f"confirmare, {best} ore: cost {100 * avg(z, f'c{best}'):.4f}% față de {100 * avg(z, 'acum'):.4f}%; economie {100 * save:.4f}% [{100 * lo:.4f}, {100 * hi:.4f}] |", "TRECE" if ok else "NU TRECE")
    ratio = avg(z, f"c{best}") / avg(z, "acum")
    out = {"asteptare": best, "economie": save, "interval90": [lo, hi], "raport_cost": ratio, "trece": bool(ok)}
    import v33 as Z
    px = pd.read_pickle(Z.F).ffill()
    e = Z.net(px, Z.sleeves(px)["E1 trend"]).net
    for n, k in (("acum", 1.0), ("ordine răbdătoare", ratio), ("dacă toate ar fi maker (ideal)", MAKER / avg(z, "acum"))):
        c = V.run(w, m.ret, m.fund, m.cost, k).loc["2021":]
        a, b = V.stats(c, "2021-01-01", X.B), Z.simple(Z.mix(c.net, e.reindex(c.index).fillna(0)).net, "2021", X.B)
        out[n] = {"V2.9b": a, "V3.3": b}
        print(f"{n:32} V2.9b sold {1000 * (1 + a['total']):.0f}, {100 * a['zi']:.3f}%/zi, DD {100 * a['dd']:.0f}%, taxe {V.usd(c, '2021', X.B).costuri.sum():.0f} | V3.3 sold {1000 * (1 + b['total']):.0f}, {100 * b['zi']:.3f}%/zi, DD {100 * b['dd']:.1f}%")
    (V.REP / "v34.json").write_text(json.dumps(out, indent=1, default=float))
