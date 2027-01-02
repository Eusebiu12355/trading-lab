"""V2.7: cercetare pe portofoliu de perpetuale. Reguli și criterii fixate în rapoarte/criterii_v27.md.

Folosire: python3 lab/v27.py alege   (antrenare și validare; nu calculează testul)
          python3 lab/v27.py test    (o singură dată, după alegere)

Convenții: poziția hotărâtă la închiderea zilei t se ține de la t la t+1. Costul se plătește la fiecare schimbare de
poziție, inclusiv reechilibrarea. Finanțarea zilei t+1: cine e pe urcare plătește rata pozitivă. Tot contul se reinvestește.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA, REP = ROOT / "user_data" / "data" / "binance", ROOT / "rapoarte" / "v27"
TRAIN, VALID, TEST = ("2021-01-01", "2023-12-31"), ("2024-01-01", "2025-06-30"), ("2025-07-01", "2026-06-30")
MAJORS = ["BTCUSDT", "ETHUSDT"]
TAKER, SLIP_BIG, SLIP_ALT = 0.0005, 0.0002, 0.0005
# nu sunt monede cu direcție proprie: stabile și indici
SKIP = {"USDCUSDT", "BUSDUSDT", "TUSDUSDT", "FDUSDUSDT", "USDPUSDT", "BTCDOMUSDT", "DEFIUSDT", "FOOTBALLUSDT", "BLUEBIRDUSDT"}


def load(end):
    """Matrice zi x monedă, tăiate la `end`, ca testul să nu poată fi atins din greșeală."""
    d = pd.read_pickle(DATA / "zile.pkl")
    d = d[(d.ts <= end) & ~d.sym.isin(SKIP)]
    px, vol = d.pivot(index="ts", columns="sym", values="close"), d.pivot(index="ts", columns="sym", values="qvol")
    days = pd.date_range(px.index[0], px.index[-1])
    px, vol = px.reindex(days), vol.reindex(days)
    f = pd.read_pickle(DATA / "finantare.pkl")
    f = f[(f.ts < pd.Timestamp(end) + pd.Timedelta(days=1)) & f.sym.isin(px.columns)]
    # plata de la 00:00 aparține zilei care tocmai s-a încheiat
    f["day"] = (f.ts - pd.Timedelta(minutes=1)).dt.floor("D")
    fund = f.pivot_table(index="day", columns="sym", values="rate", aggfunc="sum").reindex(index=days, columns=px.columns)
    return px, vol, fund


class Market:
    def __init__(self, end):
        self.px, self.vol, self.fund = load(end)
        self.ret = self.px.pct_change(fill_method=None)
        dv = self.vol.where(self.vol > 0).rolling(30, min_periods=30).mean()
        self.rank = dv.where(self.px.notna()).rank(axis=1, ascending=False)
        self.sd = self.ret.rolling(30, min_periods=20).std()
        self.cost = pd.Series(TAKER + SLIP_ALT, index=self.px.columns)
        self.cost[MAJORS] = TAKER + SLIP_BIG
        h = pd.read_pickle(DATA / "ore.pkl")
        h = h[h.ts < pd.Timestamp(end) + pd.Timedelta(days=1)]
        self.h = {c: h.pivot(index="ts", columns="sym", values=c) for c in ("high", "low", "close")}

    def top(self, n):
        return self.rank <= n


def run(w, ret, fund, cost, mult=1.0):
    """Randament net pe perioadă și componente, pentru ponderi `w` hotărâte la închidere."""
    w = w.reindex(columns=ret.columns).fillna(0.0)
    r, fu = ret.fillna(0.0).values, fund.reindex(index=ret.index, columns=ret.columns).fillna(0.0).values
    W = w.values
    held = np.vstack([np.zeros(W.shape[1]), W[:-1]])
    gross, funding = (held * r).sum(1), -(held * fu).sum(1)
    grown = held * (1 + r) / (1 + gross)[:, None]           # cât a ajuns poziția până la închidere
    trade = np.abs(W - grown)
    fees = (trade * cost.reindex(w.columns).values).sum(1) * mult
    return pd.DataFrame({"net": gross + funding - fees, "gross": gross, "funding": funding, "fees": fees,
                         "turn": trade.sum(1), "expo": np.abs(W).sum(1), "orders": (trade > 1e-3).sum(1)}, index=ret.index)


def cap(w, limit=1.0):
    s = w.abs().sum(axis=1)
    return w.mul((limit / s.where(s > limit)).fillna(1.0), axis=0)


def weekly(w):
    return w[w.index.dayofweek == 0].reindex(w.index).ffill().fillna(0.0)


# ---------- familiile ----------
def trend(m, look, both, big):
    uni = pd.DataFrame(False, index=m.px.index, columns=m.px.columns)
    if big:
        uni[MAJORS] = m.px[MAJORS].notna()
        n = 2
    else:
        uni, n = m.top(10), 10
    s = np.sign(m.px / m.px.shift(look) - 1)
    s = s if both else s.clip(lower=0)
    # fiecare monedă: risc egal, 20% pe an pe total; plafon 1/n din cont
    size = (0.20 / np.sqrt(365) / m.sd / np.sqrt(n)).clip(upper=1 / n)
    return cap((s * size).where(uni).fillna(0.0))


def spread(m, score, n=20, k=5):
    x = score.where(m.top(n) & m.px.notna())
    hi, lo = x.rank(axis=1, ascending=False), x.rank(axis=1)
    ok = x.count(axis=1) >= 2 * k
    w = ((hi <= k).astype(float) - (lo <= k).astype(float)) * 0.5 / k
    return w.where(ok, 0.0)


def hourly(m, kind, n):
    """BTC și ETH pe 1 oră, jumătate din cont pe fiecare; întoarce randamentul zilnic."""
    c = m.h["close"]
    if kind == "spargere":                                  # peste maximul / sub minimul ultimelor n ore, până la semnalul opus
        up, dn = c > m.h["high"].rolling(n).max().shift(1), c < m.h["low"].rolling(n).min().shift(1)
        pos = pd.DataFrame(np.nan, index=c.index, columns=c.columns).mask(up, 1.0).mask(dn, -1.0).ffill()
    else:                                                   # sub/peste medie cu 2 abateri, până la medie
        ma, sd = c.rolling(n).mean(), c.rolling(n).std()
        z = ((c - ma) / sd).values
        out, p = np.zeros_like(z), np.zeros(z.shape[1])
        for i in range(len(z)):
            p = np.where(z[i] < -2, 1.0, np.where(z[i] > 2, -1.0, np.where(p * z[i] >= 0, 0.0, p)))
            out[i] = p
        pos = pd.DataFrame(out, index=c.index, columns=c.columns)
    ret = c.pct_change(fill_method=None)
    f = pd.read_pickle(DATA / "finantare.pkl")
    f = f[f.sym.isin(MAJORS) & (f.ts <= c.index[-1])]
    fu = f.assign(ts=(f.ts - pd.Timedelta(minutes=1)).dt.floor("h")).pivot_table(index="ts", columns="sym", values="rate", aggfunc="sum")
    return pos.fillna(0.0) * 0.5, ret, fu


def carry(m, days):
    """Spot cumpărat și perpetual vândut în părți egale, doar când finanțarea medie acoperă costul. Preț neutru (aproximație)."""
    avg = m.fund[MAJORS].rolling(days).mean()
    on = pd.DataFrame(np.nan, index=avg.index, columns=MAJORS).mask(avg > 0.0002, 1.0).mask(avg < 0, 0.0).ffill().fillna(0.0)
    return on * 0.25                                        # câte 25% spot + 25% perpetual pe monedă


def variants(m):
    v = {}
    for look in (20, 60, 120):
        for both in (0, 1):
            for big in (1, 0):
                v[f"T{look}{'_ambele' if both else '_urcare'}{'_BTCETH' if big else '_top10'}"] = ("T", trend(m, look, both, big))
    for look in (7, 14, 30):
        s = m.px / m.px.shift(look) - 1
        v[f"X{look}_zi"], v[f"X{look}_sapt"] = ("X", spread(m, s)), ("X", weekly(spread(m, s)))
    for look in (1, 3):
        v[f"R{look}"] = ("R", spread(m, -(m.px / m.px.shift(look) - 1)))
    for look in (3, 7, 14):
        v[f"F{look}"] = ("F", spread(m, -m.fund.rolling(look).mean()))
    for kind in ("spargere", "revenire"):
        for n in (24, 48, 96):
            v[f"I_{kind}{n}"] = ("I", (kind, n))
    for d in (3, 7):
        v[f"C{d}"] = ("C", d)
    return v


def daily(h):
    """Adună orele în zile: net compus, componente adunate, expunere medie."""
    g = h.groupby(h.index.floor("D"))
    d = g[["gross", "funding", "fees", "turn", "orders"]].sum()
    d["net"] = g["net"].apply(lambda x: (1 + x).prod() - 1)
    d["expo"] = g["expo"].mean()
    return d


def result(m, fam, x, mult=1.0):
    if fam == "I":
        w, ret, fu = hourly(m, *x)
        return daily(run(w, ret, fu, m.cost[MAJORS], mult))
    if fam == "C":
        w = carry(m, x)
        # două picioare: spot (taker spot Kraken 0,40%) și perpetual; câștigul e doar finanțarea
        c = pd.Series(0.0040 + TAKER + 2 * SLIP_BIG, index=MAJORS)
        zero = m.ret[MAJORS] * 0
        out = run(w, zero, -m.fund[MAJORS], c, mult)
        out["expo"] *= 2
        return out
    return run(x, m.ret, m.fund, m.cost, mult)


def stats(d, a, b):
    d = d.loc[a:b]
    r = d.net
    eq = (1 + r).cumprod()
    down = np.sqrt((r.clip(upper=0) ** 2).mean())
    return {"total": eq.iloc[-1] - 1, "zi": eq.iloc[-1] ** (1 / len(r)) - 1, "dd": (1 - eq / eq.cummax().clip(lower=1)).max(),
            "sharpe": r.mean() / r.std() * 365 ** 0.5 if r.std() > 0 else 0.0,
            "sortino": r.mean() / down * 365 ** 0.5 if down > 0 else 0.0,
            "brut": d.gross.sum(), "finantare": d.funding.sum(), "costuri": d.fees.sum(), "rulaj": d.turn.mean(),
            "expunere": d.expo.mean(), "ordine_zi": d.orders.mean(), "zile_cu_ordine": (d.orders > 0).mean(),
            "zile_plus": (r > 0).mean(), "zile": len(r)}


def combine(parts):
    """Risc egal între familii, țintă 20% pe an, expunere totală cel mult 100%; ponderile folosesc doar trecutul."""
    net = pd.DataFrame({k: p.net for k, p in parts.items()}).fillna(0.0)
    sd = net.rolling(60, min_periods=30).std().shift(1)
    k = (0.20 / np.sqrt(365) / np.sqrt(len(parts)) / sd.replace(0, np.nan)).clip(upper=1.0).fillna(0.0)
    expo = pd.DataFrame({n: p.expo.reindex(net.index).fillna(0) for n, p in parts.items()})
    tot = (k * expo).sum(axis=1)
    k = k.mul((1 / tot.where(tot > 1)).fillna(1.0), axis=0)
    out = pd.DataFrame({c: sum(k[n] * p[c].reindex(net.index).fillna(0) for n, p in parts.items())
                        for c in ("net", "gross", "funding", "fees", "turn", "expo")})
    extra = sum(k[n].diff().abs().fillna(0) * expo[n] for n in parts) * (TAKER + SLIP_ALT)   # schimbarea ponderilor costă și ea
    out["fees"] += extra
    out["net"] -= extra
    out["orders"] = sum((k[n] > 0) * p.orders.reindex(net.index).fillna(0) for n, p in parts.items())
    return out


def line(name, s):
    return (f"{name:24} {100 * s['zi']:+.4f}%/zi  tot {100 * s['total']:+7.1f}%  DD {100 * s['dd']:5.1f}%  Sh {s['sharpe']:+.2f}"
            f"  brut {100 * s['brut']:+6.0f}  fin {100 * s['finantare']:+5.0f}  cost {100 * s['costuri']:5.0f}  ord/zi {s['ordine_zi']:.1f}")


def choose():
    m = Market(VALID[1])
    print("monede pe zi în univers:", int(m.px.loc["2021-01-01"].notna().sum()), "->", int(m.px.iloc[-1].notna().sum()))
    best, rows = {}, {}
    for name, (fam, x) in variants(m).items():
        d = result(m, fam, x)
        tr, va = stats(d, *TRAIN), stats(d, *VALID)
        rows[name] = {"familie": fam, "antrenare": tr, "validare": va}
        print(line(name, tr), "| VALID", f"{100 * va['zi']:+.4f}%/zi DD {100 * va['dd']:.0f}% Sh {va['sharpe']:+.2f}")
        if fam not in best or tr["sharpe"] > rows[best[fam]]["antrenare"]["sharpe"]:
            best[fam] = name
    keep = [n for n in best.values() if rows[n]["antrenare"]["sharpe"] > 0.5 and rows[n]["validare"]["sharpe"] > 0.5]
    print("\ncea mai bună pe antrenare din fiecare familie:", best, "\nintră în V2.7:", keep)
    REP.mkdir(parents=True, exist_ok=True)
    (REP / "alegere.json").write_text(json.dumps({"alese": keep, "variante": rows}, indent=1, default=float))
    return keep


def orders(m, names, v, parts, a):
    """Jurnalul ordinelor (fracții din cont) de la data `a`: familie, monedă, schimbarea poziției."""
    rows = []
    for n in names:
        fam, x = v[n]
        w = (carry(m, x) if fam == "C" else x).loc[a:]
        ch = w.fillna(0).diff().stack()
        ch = ch[ch.abs() > 1e-3]
        rows.append(pd.DataFrame({"familie": n, "schimbare_din_cont": ch.round(4)}).rename_axis(["zi", "moneda"]).reset_index())
    return pd.concat(rows).sort_values(["zi", "familie", "moneda"])


def usd(d, a, b, start=1000.0):
    """Contul în USD: fiecare zi pornește de la soldul de ieri."""
    d = d.loc[a:b]
    end = start * (1 + d.net).cumprod()
    begin = end.shift(1).fillna(start)
    o = pd.DataFrame({c: d[c] * begin for c in ("gross", "funding", "net")})
    o["costuri"] = -d.fees * begin
    o.insert(0, "sold", end)
    return o.rename(columns={"gross": "pret", "funding": "finantare", "net": "profit"})


def test():
    keep = json.loads((REP / "alegere.json").read_text())["alese"]
    m = Market(TEST[1])
    v = variants(m)
    parts = {n: result(m, *v[n]) for n in keep}
    main = combine(parts)
    rep = {"V2.7": main,
           "V2.7 costuri x2": combine({n: result(m, *v[n], 2.0) for n in keep}),
           "V2.7 fara C": combine({n: p for n, p in parts.items() if v[n][0] != "C"}),
           **parts}
    late = {n: (V[0], V[1].shift(1).fillna(0.0)) for n, V in v.items() if n in keep and V[0] in "TXRF"}
    rep["V2.7 intarziat 1 zi"] = combine({**parts, **{n: result(m, *x) for n, x in late.items()}})
    for lev in (1.5, 2.0):                                  # doar informativ: fără marjă și lichidări
        d = main.copy()
        d[["net", "gross", "funding", "fees", "expo"]] *= lev
        rep[f"V2.7 levier {lev}"] = d
    btc = pd.DataFrame(0.0, index=main.index, columns=main.columns)
    btc["net"] = btc["gross"] = m.ret["BTCUSDT"].fillna(0)
    btc["expo"] = 1.0
    rep["doar tii BTC"] = btc
    out = {}
    for n, d in rep.items():
        out[n] = {k: stats(d, *p) for k, p in (("antrenare", TRAIN), ("validare", VALID), ("test", TEST))}
        print(line(n, out[n]["test"]))
    acc = usd(main, *TEST)
    pos, neg = acc.profit.clip(lower=0).sum(), acc.profit.clip(upper=0).sum()
    print(f"\ncont test: 1000 -> {acc.sold.iloc[-1]:.2f} | zile plus +{pos:.2f}, zile minus {neg:.2f} | preț {acc.pret.sum():+.2f}, "
          f"finanțare {acc.finantare.sum():+.2f}, costuri {acc.costuri.sum():.2f}")
    s = out["V2.7"]["test"]
    ok = {"profit > 0": s["total"] > 0, "scădere < 20%": s["dd"] < 0.2, "Sharpe > 1": s["sharpe"] > 1,
          "profit la costuri x2": out["V2.7 costuri x2"]["test"]["total"] > 0}
    print("criterii:", {k: bool(x) for k, x in ok.items()}, "| TRECE" if all(ok.values()) else "| NU TRECE",
          "| 0,1%/zi:", "atins" if s["zi"] >= 0.001 else "NEATINS")
    print("luni:", {str(k): f"{x:+.1%}" for k, x in main.net.loc[TEST[0]:TEST[1]].groupby(
        main.loc[TEST[0]:TEST[1]].index.to_period("M")).apply(lambda r: (1 + r).prod() - 1).items()})
    usd(main, TRAIN[0], TEST[1]).round(4).to_csv(REP / "cont_2021-2026.csv", index_label="zi")
    acc.round(4).to_csv(REP / "cont_test.csv", index_label="zi")
    orders(m, keep, v, parts, TEST[0]).to_csv(REP / "ordine_test.csv", index=False)
    (REP / "rezultate.json").write_text(json.dumps({"criterii": {k: bool(x) for k, x in ok.items()}, "rezultate": out}, indent=1, default=float))


if __name__ == "__main__":
    if sys.argv[1:] == ["alege"]:
        choose()
    elif sys.argv[1:] == ["test"]:
        test()
    else:
        sys.exit(__doc__)
