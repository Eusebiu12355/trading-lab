"""Confirmarea V2.8 pe iul-dec 2026, O SINGURĂ DATĂ. Regula și criteriile: rapoarte/v27/RAPORT.md, punctul 5 (scrise înainte).

Folosire: python3 lab/v28_confirmare.py date    (descarcă, arată doar câte rânduri lipsesc)
          python3 lab/v28_confirmare.py ruleaza (rezultatul)
"""
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

import v27 as V
import v27_date as D

A, B = "2026-07-01", "2026-12-31"
NEW = V.DATA.parent / "binance_h2"
ROOT = "data/futures/um/"


def months(job):
    """Ultimele 6 luni ale unui contract din arhiva lunară, ce există."""
    kind, sym, cols, names = job
    keys = [k for k in D.listing(f"{ROOT}monthly/{kind.format(sym)}", "file") if "2026-07" <= k[-11:-4] <= "2026-12"]
    return frame([D.read(k, cols) for k in keys], sym, names)


def december(job):
    """Decembrie pe zile: arhiva lunară încă nu e publicată pentru prețuri."""
    sym, cols, names = job
    keys = [k for k in D.listing(f"{ROOT}daily/klines/{sym}/1d/", "file") if "2026-12-01" <= k[-14:-4] <= B]
    return frame([D.read(k, cols) for k in keys], sym, names)


def frame(parts, sym, names):
    if not parts:
        return None
    d = pd.concat(parts)
    d.columns = names
    d["sym"] = sym
    return d


def pull(fn, jobs):
    with ThreadPoolExecutor(48) as ex:
        d = pd.concat([x for x in ex.map(fn, jobs) if x is not None], ignore_index=True)
    d["ts"] = pd.to_datetime(d["ts"], unit="ms")
    return d


def data():
    NEW.mkdir(exist_ok=True)
    syms = [p.split("/")[-2] for p in D.listing(ROOT + "monthly/klines/", "dir")]
    syms = [s for s in syms if re.fullmatch(r"[A-Z0-9]+USDT", s)]
    cols, names = [0, 1, 2, 3, 4, 7], ["ts", "open", "high", "low", "close", "qvol"]
    px = pull(months, [("klines/{}/1d/", s, cols, names) for s in syms])
    live = sorted(px[px.ts >= "2026-11-25"].sym.unique())       # cele apărute în decembrie nu au 30 de zile de volum
    dec = pull(december, [(s, cols, names) for s in live])
    fu = pull(months, [("fundingRate/{}/", s, [0, 2], ["ts", "rate"]) for s in syms])
    for name, new in (("zile.pkl", pd.concat([px, dec])), ("finantare.pkl", fu)):
        old = pd.read_pickle(V.DATA / name)
        full = pd.concat([old, new], ignore_index=True).drop_duplicates(["sym", "ts"]).sort_values(["sym", "ts"])
        full.to_pickle(NEW / name)
    pd.read_pickle(V.DATA / "ore.pkl").to_pickle(NEW / "ore.pkl")   # nefolosit de V2.8
    allpx = pd.concat([px, dec]).drop_duplicates(["sym", "ts"])
    n = allpx.groupby("sym").ts.agg(["min", "max", "count"])
    gaps = ((n["max"] - n["min"]).dt.days + 1 - n["count"]).sum()
    fdays = fu.assign(d=(fu.ts - pd.Timedelta(minutes=1)).dt.floor("D"))[["sym", "d"]].drop_duplicates()
    miss = allpx[["sym", "ts"]].merge(fdays, left_on=["sym", "ts"], right_on=["sym", "d"], how="left").d.isna()
    print(len(n), "contracte,", len(allpx), "zile-monedă, până la", allpx.ts.max().date(), "| goluri de preț:", int(gaps),
          "| zile fără finanțare:", f"{miss.mean():.1%}", "din care decembrie:", f"{miss[(allpx.ts >= '2026-12-01').values].mean():.1%}")


def run():
    V.DATA, V.TEST = NEW, (A, B)
    import v28_rezistenta as R                                   # își încarcă piața până la V.TEST[1]
    w = R.mom((7, 14, 30))
    main, twice = R.target(w), R.target(w, mult=2.0)
    s, s2, c = V.stats(main, A, B), V.stats(twice, A, B), V.usd(main, A, B)
    btc = R.m.px.BTCUSDT
    print(V.line("V2.8", s), "\n" + V.line("V2.8 costuri x2", s2))
    print(f"1000 -> {c.sold.iloc[-1]:.2f} | preț {c.pret.sum():+.2f}, finanțare {c.finantare.sum():+.2f}, costuri {c.costuri.sum():.2f}"
          f" | zile plus {s['zile_plus']:.0%} (+{c.profit.clip(lower=0).sum():.2f}), minus {c.profit.clip(upper=0).sum():.2f}"
          f" | BTC {btc.loc[B] / btc.loc['2026-06-30'] - 1:+.1%}")
    r = main.net.loc[A:B]
    print("luni:", {str(k): f"{(1 + g).prod() - 1:+.1%}" for k, g in r.groupby(r.index.to_period("M"))})
    pnl = (w.shift(1) * (R.m.ret - R.m.fund.fillna(0))).loc[A:B].sum().sort_values()
    print("ajută:", pnl.tail(4).round(3).to_dict(), "strică:", pnl.head(4).round(3).to_dict())
    same = V.stats(main, "2021-01-01", "2026-06-30")
    print("verificare: 2021 - iun 2026 dă tot", round(1000 * (1 + same["total"]), 2), "(raport: 4287.32)")
    ok = {"profit > 0": s["total"] > 0, "scădere < 15%": s["dd"] < 0.15, "profit la costuri x2": s2["total"] > 0}
    print({k: bool(x) for k, x in ok.items()}, "TRECE" if all(ok.values()) else "NU TRECE", "| 0,1%/zi:", "atins" if s["zi"] >= 0.001 else "neatins")
    c.round(4).to_csv(V.REP / "v28_confirmare.csv", index_label="zi")
    (V.REP / "v28_confirmare.json").write_text(json.dumps({"criterii": {k: bool(x) for k, x in ok.items()}, "v28": s, "costuri_x2": s2}, indent=1, default=float))


if __name__ == "__main__":
    {"date": data, "ruleaza": run}.get("".join(sys.argv[1:]), lambda: sys.exit(__doc__))()
