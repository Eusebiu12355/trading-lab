"""Cât de solidă e familia X (puternice contra slabe)? Tot ce e aici a văzut deja 2021-2026H1: explorare, nu dovadă."""
import json
import urllib.request
import warnings

import pandas as pd

import v27 as V

warnings.filterwarnings("ignore")
m = V.Market(V.TEST[1])
ALL = ("2021-01-01", V.TEST[1])


def mom(looks, n=20, k=5, allow=None):
    """Media pozițiilor pe mai multe ferestre; `allow` restrânge monedele."""
    out = 0
    keep, rank = m.rank, m.rank
    if allow is not None:
        m.rank = m.vol.where(m.vol > 0).rolling(30, min_periods=30).mean().where(m.px.notna() & allow).rank(axis=1, ascending=False)
    for L in looks:
        out = out + V.spread(m, m.px / m.px.shift(L) - 1, n, k) / len(looks)
    m.rank = keep
    return out


def target(w, vol=0.20, cost=None, mult=1.0):
    """Mărime după volatilitatea din ultimele 60 de zile, fără levier."""
    c = m.cost if cost is None else cost
    sd = V.run(w, m.ret, m.fund, c).net.rolling(60, min_periods=30).std()
    k = (vol / 365 ** 0.5 / sd).clip(upper=1).fillna(0)
    return V.run(w.mul(k, axis=0), m.ret, m.fund, c, mult)


def show(name, d):
    s = [V.stats(d, *p) for p in (V.TRAIN, V.VALID, V.TEST, ALL)]
    print(f"{name:38}" + " | ".join(f"{100 * x['zi']:+.3f} Sh{x['sharpe']:+.1f} DD{100 * x['dd']:.0f}" for x in s))


if __name__ == "__main__":
    print(f"{'%/zi':38}antrenare | validare | test | tot")
    for n, k in ((10, 3), (20, 5), (30, 5), (40, 10)):
        for looks in ((7,), (14,), (30,), (7, 14, 30)):
            show(f"primele {n}, {k}+{k}, ferestre {looks}", V.run(mom(looks, n, k), m.ret, m.fund, m.cost))
    w = mom((7, 14, 30))
    print("--- varianta cu 3 ferestre, primele 20, mărime după volatilitate 20%")
    show("de bază", target(w))
    show("costuri x3", target(w, mult=3))
    show("intrare cu o zi întârziere", target(w.shift(1).fillna(0)))
    age = m.px.notna().cumsum() > 180
    show("doar monede mai vechi de 180 zile", target(mom((7, 14, 30), allow=age)))
    a = json.load(urllib.request.urlopen("https://api.kraken.com/0/public/AssetPairs", timeout=30))["result"]
    kr = {p["wsname"].split("/")[0].replace("XBT", "BTC").replace("XDG", "DOGE") for p in a.values() if p["wsname"].endswith("/USD")}
    ok = pd.Series([c[:-4].removeprefix("1000000").removeprefix("1000") in kr for c in m.px.columns], index=m.px.columns)
    allow = pd.DataFrame([ok.values] * len(m.px), index=m.px.index, columns=m.px.columns)
    print("monede listate azi pe Kraken (spot):", int(ok.sum()), "din", len(ok))
    show("doar monede de pe Kraken (azi)", target(mom((7, 14, 30), allow=allow)))
    pnl = (w.shift(1) * (m.ret - m.fund.fillna(0))).loc[ALL[0]:]
    by = pnl.sum().sort_values()
    bad = list(by.tail(10).index)
    print("top 10 contribuții:", by.tail(10).round(2).to_dict(), "din total", round(by.sum(), 2))
    w2 = w.copy()
    w2[bad] = 0
    show("fără cele mai bune 10 monede", target(w2))
    long, short = (pnl.where(w.shift(1) > 0).sum().sum(), pnl.where(w.shift(1) < 0).sum().sum())
    print("din cumpărate:", round(long, 2), "din vândute:", round(short, 2))
    d = target(w).net.loc[ALL[0]:]
    top = d.sort_values(ascending=False)
    print("fără cele mai bune 10 zile: %.3f%%/zi" % (100 * (((1 + d.drop(top.index[:10])).prod()) ** (1 / len(d)) - 1)))
    print("pe ani:", {y: f"{(1 + g).prod() - 1:+.0%}" for y, g in d.groupby(d.index.year)})
