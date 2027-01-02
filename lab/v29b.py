"""V2.9b pe bani de joacă, zilnic: 1.000 $ fără levier și 1.000 $ cu levier 1,5. Reguli: rapoarte/criterii_v29b.md.

Folosire: python3 lab/v29b.py DOSAR    (rulat de .github/workflows/semnale.yml; starea stă pe ramura date-v29b)
          python3 lab/v29b.py baza                  (o singură dată: istoricul de pornire, din v28_confirmare.py date)

Semnalul: la închiderea zilei (00:00 UTC). Ordinul: la prima oră fixă DUPĂ ce decizia e scrisă, cu prețul din arhivă de la acea oră.
Finanțarea zilnică se reface din prima contractului (noi 2026: corelație 0,999 cu cea reală, care apare doar lunar).
"""
import json
import sys
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from http.client import HTTPException
from pathlib import Path

import numpy as np
import pandas as pd

import v27 as V
import v27_date as D
import v30 as X

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "lab" / "v29b_baza.csv.gz"
UM = "data/futures/um/"
ACC = {"fara": (1.0, 1.0), "levier": (1.5, 1.0), "fara_x2": (1.0, 2.0), "levier_x2": (1.5, 2.0)}   # (levier, costuri)
FMT = "%Y-%m-%d"


def cost(s):
    return V.TAKER + (V.SLIP_BIG if s in V.MAJORS else V.SLIP_ALT)


def many(fn, items):
    items = list(items)
    with ThreadPoolExecutor(32) as ex:
        return dict(zip(items, ex.map(fn, items)))


def table(key, cols):
    """Un fișier din arhivă sau None dacă nu există (404), e gol (contract mort) ori rămâne stricat."""
    for i in range(2):
        try:
            return D.read(key, cols)
        except TypeError:                   # D.get întoarce None la 404
            return None
        except (zipfile.BadZipFile, HTTPException, pd.errors.EmptyDataError):
            time.sleep(1)
    return None


def rates(sym, day, hours):
    """{ora plății: rata} pentru o zi, din prima pe minute: media cu greutăți crescătoare, plus dobânda plafonată."""
    d = table(f"{UM}daily/premiumIndexKlines/{sym}/1m/{sym}-1m-{day}.zip", [0, 4])
    if d is None:
        return None
    minute = ((d.iloc[:, 0] - pd.Timestamp(day).value // 10**6) // 60000).astype(int)
    due = 0.0 if sym == "BNBUSDT" else 0.0001      # BNB nu are dobândă
    p, out = pd.Series(d.iloc[:, 1].values, index=minute), {}
    for h in range(hours, 25, hours):
        x = p[(p.index >= (h - hours) * 60) & (p.index < h * 60)]
        if len(x):
            m = np.average(x, weights=np.arange(1, len(x) + 1))
            out[h] = float((m + np.clip(due - m, -0.0005, 0.0005)) * hours / 8)
    return out


def interval(sym, day):
    """La câte ore se plătește finanțarea: din ultima lună publicată; 4 dacă nu se știe."""
    first = pd.Timestamp(day).replace(day=1)
    for back in (1, 2):
        mon = (first - pd.DateOffset(months=back)).strftime("%Y-%m")
        d = table(f"{UM}monthly/fundingRate/{sym}/{sym}-fundingRate-{mon}.zip", [0, 1])
        if d is not None and len(d):
            return int(d.iloc[-1, 1])
    return 4


def fetch(day, hist, extra):
    """Rândurile zilei (toate contractele) și ratele pe ore; None dacă arhiva nu e încă publicată."""
    if table(f"{UM}daily/klines/BTCUSDT/1d/BTCUSDT-1d-{day}.zip", [0]) is None:
        return None
    syms = [p.split("/")[-2] for p in D.listing(UM + "daily/klines/", "dir")]
    syms = [s for s in syms if s.isalnum() and s.isascii() and s.endswith("USDT") and s not in V.SKIP]
    rows = {s: d.iloc[0] for s, d in many(lambda s: table(f"{UM}daily/klines/{s}/1d/{s}-1d-{day}.zip", [4, 7]), syms).items() if d is not None}
    before = set(hist[hist.ts == hist.ts.max()].sym)
    if len(before & set(rows)) < 0.95 * len(before):
        return None                          # se publică chiar acum
    liquid = hist[hist.ts > hist.ts.max() - pd.Timedelta(days=30)].groupby("sym").qvol.sum().nlargest(100).index
    today = pd.Series({s: r.iloc[1] for s, r in rows.items()}).nlargest(40).index
    want = [s for s in sorted(set(liquid) | set(today) | set(extra)) if s in rows]
    step = many(lambda s: interval(s, day), want)
    fr = many(lambda s: rates(s, day, step[s]), want)
    if sum(v is None for v in fr.values()) > 0.05 * len(want):
        return None
    new = pd.DataFrame([{"ts": pd.Timestamp(day), "sym": s, "close": r.iloc[0], "qvol": round(r.iloc[1]),
                         "fund": round(sum(fr[s].values()), 8) if fr.get(s) else None} for s, r in rows.items()])
    return new, {s: v or {} for s, v in fr.items()}


class Market:
    def __init__(self, d):
        days = pd.date_range(d.ts.min(), d.ts.max())
        self.px, self.vol, self.fund = (d.pivot(index="ts", columns="sym", values=c).reindex(days) for c in ("close", "qvol", "fund"))
        self.ret = self.px.pct_change(fill_method=None)
        self.sd = self.ret.rolling(30, min_periods=20).std()
        self.cost = pd.Series({s: cost(s) for s in self.px.columns})
        self.top = lambda n: self.rank <= n


def weights(hist):
    w = X.book(Market(hist), "A").iloc[-1]
    return {s: round(float(x), 6) for s, x in w.items() if abs(x) > 1e-4}


def settle(acc, lev, mult, bars, fund, order=None, hour=None):
    """O zi pentru un cont. `bars[s]`: 24 x (deschis, maxim, minim, închis). Întoarce ordinele făcute."""
    done = []
    for h in range(24):
        if order is not None and h == hour and acc["sold"] > 0:
            e = acc["sold"]
            for s in sorted(set(order) | set(acc["poz"])):
                goal = lev * order.get(s, 0.0) * e if s in bars else 0.0
                move = goal - acc["poz"].get(s, 0.0)
                fee = abs(move) * cost(s) * mult
                acc["sold"] -= fee
                acc["taxe"] -= fee
                acc["poz"][s] = goal
                if abs(move) >= 1:
                    done.append({"s": s, "usd": round(move, 2), "taxa": round(fee, 4)})
            acc["poz"] = {s: n for s, n in acc["poz"].items() if n}
        gain = worst = 0.0
        for s, n in acc["poz"].items():
            b = bars.get(s, {}).get(h)
            if b is None:
                continue
            prev = b[0] if h == hour or h == 0 and s not in acc["ult"] else acc["ult"].get(s, b[0])
            gain += n * (b[3] / prev - 1)
            worst += n * ((b[2] if n > 0 else b[1]) / prev - 1)
            acc["poz"][s] = n * b[3] / prev
        gross = sum(map(abs, acc["poz"].values()))
        if gross and acc["sold"] + worst < 0.05 * gross:
            acc.update(pret=acc["pret"] - acc["sold"], sold=0.0, poz={}, lichidat=True)
            continue
        acc["sold"] += gain
        acc["pret"] += gain
        acc["ult"] = {s: bars[s][h][3] for s in bars if h in bars[s]}
        pay = sum(n * fund.get(s, {}).get(h + 1, 0.0) for s, n in acc["poz"].items())
        acc["sold"] -= pay
        acc["fin"] -= pay
    return done


def hourly(sym, day):
    d = table(f"{UM}daily/klines/{sym}/1h/{sym}-1h-{day}.zip", [0, 1, 2, 3, 4])
    if d is None:
        return {}
    t0 = pd.Timestamp(day).value // 10**6
    return {int((r[0] - t0) // 3600_000): tuple(r[1:]) for r in d.values.tolist()}


def step(st, day, hist):
    """Închide ziua `day`. Întoarce istoricul completat sau None dacă datele nu sunt gata."""
    plan = st["plan"] if st["plan"] and st["plan"]["ora"][:10] == day else None
    held = set().union(*(a["poz"] for a in st["conturi"].values())) | set(plan["w"] if plan else ())
    got = fetch(day, hist, held)
    if got is None:
        return None
    new, fr = got
    bars = many(lambda s: hourly(s, day), held | {"BTCUSDT"})
    bars = {s: b for s, b in bars.items() if b}
    if (held | {"BTCUSDT"}) & set(new.sym) - set(bars):
        return None                          # orele unei poziții încă lipsesc
    hour = int(plan["ora"][11:13]) if plan else None
    for name, (lev, mult) in ACC.items():
        done = settle(st["conturi"][name], lev, mult, bars, fr, plan["w"] if plan else None, hour)
        if plan and name in ("fara", "levier"):
            st["ordine"] = ([{"t": plan["ora"], "cont": name, **o} for o in done] + st["ordine"])[:400]
    if plan:
        if not st["btc0"]:
            st["btc0"], st["start"] = bars["BTCUSDT"][hour][0], plan["ora"]
        st["plan"] = None
    if st["btc0"]:
        st["puncte"].append({"zi": day, **{n: round(a["sold"], 2) for n, a in st["conturi"].items()},
                             "btc": round(1000 * bars["BTCUSDT"][23][3] / st["btc0"], 2)})
    st["zi"] = day
    return pd.concat([hist, new], ignore_index=True)


def fresh(day):
    return {"zi": day, "start": None, "btc0": None, "plan": None, "puncte": [], "ordine": [], "decizii": [],
            "conturi": {n: {"sold": 1000.0, "pret": 0.0, "fin": 0.0, "taxe": 0.0, "poz": {}, "ult": {}} for n in ACC}}


def load(folder):
    return pd.concat([pd.read_csv(f, parse_dates=["ts"]) for f in [BASE, *sorted(folder.glob("date-*.csv"))]], ignore_index=True)


def main(folder, now=None):
    now = now or datetime.now(timezone.utc)
    clock = lambda: datetime.now(timezone.utc) if live else now  # noqa: E731
    live = abs((datetime.now(timezone.utc) - now).total_seconds()) < 60
    f, hist = folder / "stare.json", load(folder)
    st = json.loads(f.read_text()) if f.exists() else fresh(hist.ts.max().strftime(FMT))
    before, yesterday = st["zi"], (now - timedelta(days=1)).strftime(FMT)
    while st["zi"] < yesterday:
        day = (pd.Timestamp(st["zi"]) + pd.Timedelta(days=1)).strftime(FMT)
        got = step(st, day, hist)
        if got is None:
            print("arhiva pentru", day, "nu e gata")
            break
        hist = got
        new, out = hist[hist.ts == day], folder / f"date-{day[:7]}.csv"
        new.to_csv(out, mode="a", header=not out.exists(), index=False)
    if st["zi"] == before:
        return None
    if st["zi"] == yesterday:                # numai decizia de azi; zilele ratate nu se inventează
        w, t = weights(hist), clock()
        at = (t + timedelta(minutes=5)).replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
        st["plan"] = {"zi": yesterday, "scris": t.strftime("%Y-%m-%dT%H:%M:%SZ"), "ora": at.strftime("%Y-%m-%dT%H:00:00Z"), "w": w}
        st["decizii"].append(st["plan"])
    f.write_text(json.dumps(st, indent=1))
    return st


def message(st):
    a, b = st["conturi"]["fara"], st["conturi"]["levier"]
    w = (st["plan"] or {"w": {}})["w"]
    up, down = ([s[:-4] for s, x in sorted(w.items(), key=lambda z: -abs(z[1])) if x * k > 0] for k in (1, -1))
    ro = lambda x: f"{x:,.2f}".replace(",", " ").replace(".", ",").replace(" ", ".")  # noqa: E731
    return (f"🧪 V2.9b, bani de joacă ({pd.Timestamp(st['zi']):%d.%m})\n"
            f"Fără levier: {ro(a['sold'])} $ (taxe {ro(a['taxe'])}, finanțare {ro(a['fin'])})\n"
            f"Levier x1,5: {ro(b['sold'])} $ (taxe {ro(b['taxe'])}, finanțare {ro(b['fin'])})\n"
            f"▲ Pe urcare: {', '.join(up[:6]) or 'nimic'}\n▼ Pe coborâre: {', '.join(down[:6]) or 'nimic'}\n"
            "Fiecare a pornit cu 1.000 $ virtuali. Tu nu trebuie să faci nimic.")


def base():
    z = pd.read_pickle(ROOT / "user_data/data/binance_h2/zile.pkl")
    z = z[(z.ts >= "2026-04-01") & ~z.sym.isin(V.SKIP) & (z.qvol > 0)]
    f = pd.read_pickle(ROOT / "user_data/data/binance_h2/finantare.pkl")
    f = f.assign(ts=(f.ts - pd.Timedelta(minutes=1)).dt.floor("D")).groupby(["sym", "ts"], as_index=False).rate.sum()
    d = z.merge(f, on=["sym", "ts"], how="left").rename(columns={"rate": "fund"})[["ts", "sym", "close", "qvol", "fund"]]
    d["qvol"], d["fund"] = d.qvol.round().astype("int64"), d.fund.round(8)
    d.sort_values(["ts", "sym"]).to_csv(BASE, index=False)
    print(len(d), "rânduri,", BASE.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    if sys.argv[1:] == ["baza"]:
        base()
    elif sys.argv[1:2] == ["trimite"]:      # după ce starea e salvată în git
        import semnale
        semnale.send(message(json.loads((Path(sys.argv[2]) / "stare.json").read_text())))
    elif len(sys.argv) > 1:
        state = main(Path(sys.argv[1]))
        print("nimic nou" if state is None else message(state))
    else:
        sys.exit(__doc__)
