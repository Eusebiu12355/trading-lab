"""Cele 3 tipare din video, pe BTC și ETH 1h. Criterii: rapoarte/criterii_tipare.md.

Rulare: python3 lab/test_tipare.py folder_pentru_date
"""
import json
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "user_data" / "strategies"))
from risk import position_size  # noqa: E402

K = 3


def ms(y, m=1, d=1):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp() * 1000)


START, SPLIT, END = ms(2021), ms(2026), ms(2026, 7)


def descarca(pair, folder):
    cale = folder / f"{pair}_1h.json"
    if cale.exists():
        return json.loads(cale.read_text())
    rows, after = {}, END
    while after > START:
        url = f"https://www.okx.com/api/v5/market/history-candles?instId={pair}&bar=1H&limit=100&after={after}"
        for attempt in range(5):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "lab"})
                data = json.load(urllib.request.urlopen(req, timeout=30))["data"]
                break
            except Exception:
                if attempt == 4:
                    raise
                time.sleep(2)
        if not data:
            break
        for r in data:
            rows[int(r[0])] = [int(r[0])] + [float(x) for x in r[1:5]]
        after = int(data[-1][0])
        time.sleep(0.11)
    out = [rows[k] for k in sorted(rows) if START <= k < END]
    cale.write_text(json.dumps(out))
    return out


def pregatire(c):
    """ATR14 și vârfurile/minimele locale, adăugate doar când devin știute."""
    atr = [c[0][2] - c[0][3]]
    for p, b in zip(c, c[1:]):
        tr = max(b[2] - b[3], abs(b[2] - p[4]), abs(b[3] - p[4]))
        atr.append(atr[-1] + (tr - atr[-1]) / 14)
    sus, jos = [], []
    for i in range(len(c)):
        j = i - K
        v = m = None
        if j >= K:
            fereastra = c[j - K:i + 1]
            if c[j][2] == max(x[2] for x in fereastra):
                v = (j, c[j][2])
            if c[j][3] == min(x[3] for x in fereastra):
                m = (j, c[j][3])
        sus.append(v)
        jos.append(m)
    return atr, sus, jos


def nivel(puncte, i, atr, alege):
    """Cel puțin 2 puncte apropiate în ultimele 100 de lumânări; întoarce nivelul sau None."""
    recente = [p for j, p in puncte if j >= i - 100]
    bune = [p for n, p in enumerate(recente)
            if any(abs(p - q) <= 0.5 * atr for m, q in enumerate(recente) if m != n)]
    return alege(bune) if bune else None


def semnale(c, tipar):
    """Lista (index semnal, stop)."""
    atr, sus, jos = pregatire(c)
    V, M, out, st = [], [], [], None
    folosit = None                      # o singură încercare pe fiecare vârf
    for i in range(1, len(c)):
        _, _, h, low, cl = c[i]
        a = atr[i]
        confirma = cl > c[i - 1][2]
        if tipar == 1:
            if st:
                st["min"] = min(st["min"], low)
                if cl < st["anulare"] or i - st["i"] > 10:
                    st = None
                elif confirma and i > st["i"]:
                    out.append((i, st["min"] - 0.1 * a))
                    st = None
            elif len(V) >= 2 and len(M) >= 2 and V[-1][1] > V[-2][1] and M[-1][1] > M[-2][1]:
                r = V[-2][1]
                if low <= r + 0.25 * a and cl >= r - 0.25 * a and i > V[-1][0] and V[-1][0] != folosit:
                    st = {"i": i, "min": low, "anulare": M[-1][1]}
                    folosit = V[-1][0]
        elif tipar == 2:
            if st:
                if cl < st["n"] - 0.25 * a or i - st["i"] > 25:
                    st = None
                elif st["retest"] is None:
                    if i - st["i"] > 20:
                        st = None
                    elif low <= st["n"] + 0.25 * a and cl > st["n"]:
                        st["retest"], st["min"] = i, low
                else:
                    st["min"] = min(st["min"], low)
                    if confirma:
                        out.append((i, st["min"] - 0.1 * a))
                        st = None
                    elif i - st["retest"] >= 5:
                        st = None
            else:
                n = nivel(V, i, a, max)
                if n and cl > n + 0.25 * a and c[i - 1][4] <= n + 0.25 * a:
                    st = {"i": i, "n": n, "retest": None, "min": low}
        else:
            if st:
                if cl < st["min"] or i - st["i"] > 20:
                    st = None
                elif V and cl > V[-1][1]:
                    out.append((i, st["min"] - 0.1 * a))
                    st = None
            if st is None:
                n = nivel(M, i, a, min)
                if n and low < n < cl and c[i - 1][4] >= n:
                    st = {"i": i, "min": low}
        if sus[i]:
            V.append(sus[i])
            V = V[-30:]
        if jos[i]:
            M.append(jos[i])
            M = M[-30:]
    return out


def tranzactii(c, sem):
    """Una câte una: intrare, stop, țintă 2R."""
    out, liber = [], -1
    for i, stop in sem:
        j = i + 1
        if i < liber or j >= len(c):
            continue
        intrare = c[j][1]
        if not 0 < stop < intrare:
            continue
        tinta = intrare + 2 * (intrare - stop)
        iesire = None
        for k in range(j, len(c)):
            _, o, h, low, _ = c[k]
            if low <= stop:
                iesire = min(o, stop)
                break
            if h >= tinta:
                iesire = max(o, tinta)
                break
        if iesire is None:
            break
        liber = k
        out.append({"ts": c[j][0], "tsx": c[k][0], "in": intrare, "out": iesire,
                    "stop": 1 - stop / intrare})
    return out


def portofel(t, cost):
    capital = 10_000.0
    ev = sorted([(x["ts"], 1, n) for n, x in enumerate(t)] + [(x["tsx"] + 1, 0, n) for n, x in enumerate(t)])
    deschise, inchise = {}, []
    for _, fel, n in ev:
        x = t[n]
        if fel:
            deschise[n] = position_size(capital, x["stop"])
        else:
            r = x["out"] / x["in"] - 1 - cost - cost * x["out"] / x["in"]
            p = deschise.pop(n) * r
            capital += p
            inchise.append((p, r / x["stop"]))
    return inchise


def masuri(t):
    cap = varf = 10_000.0
    dd = 0.0
    for p, _ in t:
        cap += p
        varf = max(varf, cap)
        dd = max(dd, 1 - cap / varf)
    plus = sum(p for p, _ in t if p > 0)
    minus = -sum(p for p, _ in t if p < 0)
    n = len(t)
    return {"n": n, "profit": (cap / 10_000 - 1) * 100, "pf": plus / minus if minus else 0.0,
            "dd": dd * 100, "win": 100 * sum(p > 0 for p, _ in t) / n if n else 0,
            "R": sum(r for _, r in t) / n if n else 0}


def main():
    folder = Path(sys.argv[1])
    date = {p: descarca(p, folder) for p in ("BTC-USDT", "ETH-USDT")}
    for p, c in date.items():
        zi = [datetime.fromtimestamp(x / 1000, timezone.utc).strftime("%Y-%m-%d") for x in (c[0][0], c[-1][0])]
        print(f"{p}: {len(c)} lumânări 1h, {zi[0]} .. {zi[1]}")
    for tipar, nume in ((1, "Pauza din trend"), (2, "Spargere și retestare"), (3, "Păcăleala de sub podea")):
        toate = []
        for c in date.values():
            toate += tranzactii(c, semnale(c, tipar))
        toate.sort(key=lambda x: x["ts"])
        print(f"\n{tipar}. {nume}")
        for cost in (0.0025, 0.001, 0.0):
            A = masuri(portofel([x for x in toate if x["ts"] < SPLIT], cost))
            B = masuri(portofel([x for x in toate if x["ts"] >= SPLIT], cost))
            for et, m in (("2021-2025", A), ("2026 H1  ", B)):
                print(f"  cost {cost * 100:.2f}% {et}: n={m['n']:4d} câștigate {m['win']:4.1f}%  "
                      f"medie {m['R']:+.2f}R  profit {m['profit']:+7.1f}%  PF {m['pf']:.2f}  scădere {m['dd']:5.1f}%")
            if cost == 0.0025:
                ok = (A["profit"] > 0 and A["pf"] >= 1.15 and A["dd"] <= 15 and A["n"] >= 100 and B["profit"] > 0)
                verdict = "TRECE" if ok else "RESPINS"
        print("  Verdict:", verdict)


if __name__ == "__main__":
    main()
