"""Aur: spargerea rezistenței (A) și aceeași regulă care învață din semnalele ei (B).

Criterii: rapoarte/criterii_aur.md. Rulare: python3 lab/test_aur.py fisier_date.json
"""
import json
import math
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent / "user_data" / "strategies"))
from risk import position_size, stop_distance  # noqa: E402


def descarca(cale: Path) -> list:
    """Lumânări [ts, o, h, l, c] de 15m din 2023; doar cele închise."""
    if cale.exists():
        return json.loads(cale.read_text())
    start = int(datetime(2023, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)
    rows, after = {}, ""
    while True:
        url = f"https://www.okx.com/api/v5/market/history-candles?instId=XAUT-USDT&bar=15m&limit=100{after}"
        for attempt in range(5):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "lab"})
                data = json.load(urllib.request.urlopen(req, timeout=30))["data"]
                break
            except Exception:
                if attempt == 4:
                    raise
                time.sleep(2)
        for r in data:
            if r[-1] == "1":
                rows[int(r[0])] = [int(r[0])] + [float(x) for x in r[1:5]]
        if not data or int(data[-1][0]) <= start:
            break
        after = f"&after={data[-1][0]}"
        time.sleep(0.11)
    out = [rows[k] for k in sorted(rows) if k >= start]
    cale.write_text(json.dumps(out))
    return out


def la_4h(c: list) -> list:
    out = {}
    for ts, o, h, l, cl in c:
        k = ts - ts % 14_400_000
        if k not in out:
            out[k] = [k, o, h, l, cl]
        else:
            b = out[k]
            b[2], b[3], b[4] = max(b[2], h), min(b[3], l), cl
    return list(out.values())


def semnale(c: list) -> list:
    """Fiecare spargere, cu intrările pentru învățare și rezultatul ei (fără cost)."""
    n = len(c)
    o, h, l, cl = (np.array([r[i] for r in c]) for i in (1, 2, 3, 4))
    ema = np.empty(n)
    ema[0] = cl[0]
    atr = np.empty(n)
    atr[0] = h[0] - l[0]
    for i in range(1, n):
        ema[i] = ema[i - 1] + 2 / 201 * (cl[i] - ema[i - 1])
        tr = max(h[i] - l[i], abs(h[i] - cl[i - 1]), abs(l[i] - cl[i - 1]))
        atr[i] = atr[i - 1] + (tr - atr[i - 1]) / 14
    out = []
    for i in range(200, n - 1):
        rez = h[i - 20:i].max()
        if not (cl[i] > rez and atr[i] > 0):
            continue
        intrare = o[i + 1]
        stop = stop_distance(atr[i], cl[i])
        pret_stop = intrare * (1 - stop)
        j, iesire = i + 1, None
        while j < n:
            if l[j] <= pret_stop:
                iesire = min(o[j], pret_stop)
                break
            if cl[j] < l[j - 10:j].min():
                if j + 1 < n:
                    j, iesire = j + 1, o[j + 1]
                break
            j += 1
        if iesire is None:
            continue  # încă deschisă
        ora = datetime.fromtimestamp(c[i][0] / 1000, timezone.utc).hour
        x = [cl[i] / ema[i] - 1, atr[i] / cl[i], (cl[i] - rez) / atr[i],
             math.sin(ora * math.pi / 12), math.cos(ora * math.pi / 12)]
        out.append({"i": i + 1, "j": j, "ts": c[i + 1][0], "tsx": c[j][0],
                    "x": x, "r": iesire / intrare - 1, "stop": stop})
    return out


def invata(sem: list, cost: float) -> None:
    """Pune pe fiecare semnal 'ia' = True/False, sau None cât încă nu știe destul."""
    luna = None
    model = None
    for s in sem:
        s["ia"] = None
        d = datetime.fromtimestamp(s["ts"] / 1000, timezone.utc)
        if (d.year, d.month) != luna:
            luna = (d.year, d.month)
            start_luna = int(datetime(d.year, d.month, 1, tzinfo=timezone.utc).timestamp() * 1000)
            vechi = [v for v in sem if v["tsx"] < start_luna]
            if len(vechi) >= 100:
                X = np.array([v["x"] for v in vechi])
                y = np.array([v["r"] - 2 * cost for v in vechi])
                m, sd = X.mean(0), X.std(0) + 1e-12
                Z = (X - m) / sd
                w = np.linalg.solve(Z.T @ Z + 10 * np.eye(Z.shape[1]), Z.T @ (y - y.mean()))
                model = (m, sd, w, y.mean())
        if model:
            m, sd, w, b = model
            s["ia"] = bool((np.array(s["x"]) - m) / sd @ w + b > 0)


def portofel(sem: list, cost: float, alege) -> list:
    """Tranzacții luate una câte una: (ts intrare, profit) din 10.000."""
    capital, liber, out = 10_000.0, -1, []
    for s in sem:
        if s["i"] <= liber or not alege(s):
            continue
        suma = position_size(capital, s["stop"])
        p = suma * (s["r"] - cost - cost * (1 + s["r"]))
        capital += p
        liber = s["j"]
        out.append((s["ts"], p))
    return out


def masuri(t: list, mijloc: int) -> dict:
    cap = varf = 10_000.0
    dd = 0.0
    for _, p in t:
        cap += p
        varf = max(varf, cap)
        dd = max(dd, 1 - cap / varf)
    plus = sum(p for _, p in t if p > 0)
    minus = -sum(p for _, p in t if p < 0)
    return {"n": len(t), "profit": (cap / 10_000 - 1) * 100, "pf": plus / minus if minus else 0.0,
            "dd": dd * 100,
            "h1": sum(p for ts, p in t if ts < mijloc) / 100,
            "h2": sum(p for ts, p in t if ts >= mijloc) / 100}


def main() -> None:
    m15 = descarca(Path(sys.argv[1]))
    zi = lambda ts: datetime.fromtimestamp(ts / 1000, timezone.utc).strftime("%Y-%m-%d")
    print(f"Date: {len(m15)} lumânări 15m, {zi(m15[0][0])} .. {zi(m15[-1][0])}")
    for nume, c in (("15m", m15), ("4h", la_4h(m15))):
        for cost in (0.0025, 0.001):
            sem = semnale(c)
            invata(sem, cost)
            start = next((s["ts"] for s in sem if s["ia"] is not None), None)
            if start is None:
                print(nume, "prea puține semnale")
                continue
            dupa = [s for s in sem if s["ts"] >= start]
            sfarsit = c[-1][0]
            mijloc = (start + sfarsit) // 2
            A = masuri(portofel(dupa, cost, lambda s: True), mijloc)
            B = masuri(portofel(dupa, cost, lambda s: s["ia"]), mijloc)
            p0 = next(r[1] for r in c if r[0] >= start)
            print(f"\n{nume}, cost {cost * 100:.2f}% pe parte, din {zi(start)}; "
                  f"cumpără-și-ține: {(c[-1][4] / p0 - 1) * 100:+.1f}%")
            for et, m in (("A regula   ", A), ("B învață   ", B)):
                print(f"  {et} n={m['n']:5d} profit {m['profit']:+7.1f}%  PF {m['pf']:.2f}  "
                      f"scădere {m['dd']:5.1f}%  jumătăți {m['h1']:+.1f}/{m['h2']:+.1f}")
            if cost == 0.0025:
                trece = (B["profit"] > 0 and B["pf"] >= 1.15 and B["dd"] <= 15 and B["n"] >= 50
                         and B["h1"] > 0 and B["h2"] > 0 and B["profit"] > A["profit"])
                print("  Verdict B:", "TRECE" if trece else "RESPINS")


if __name__ == "__main__":
    main()
