"""Robotul de probă adus de utilizator (robot_demo.py), testat pe trecut, pe 15m și 1h.

Regula lui, neschimbată: închidere peste maximul celor 48 de lumânări dinainte = cumpără tot;
sub minimul celor 24 = vinde tot; fără stop; 1000 USDT pe monedă; cost 0,12% pe operațiune.
Date: OKX BTC-USDT și ETH-USDT (robotul citește Binance), 2024-01-01 .. 2026-06-30.
Rulare: python3 lab/test_demo15.py folder_pentru_date
"""
import json
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

START = int(datetime(2024, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)
END = int(datetime(2026, 7, 1, tzinfo=timezone.utc).timestamp() * 1000)


def descarca(pair, bar, folder):
    cale = folder / f"{pair}_{bar}_2024.json"
    if cale.exists():
        return json.loads(cale.read_text())
    rows, after = {}, END
    while after > START:
        url = f"https://www.okx.com/api/v5/market/history-candles?instId={pair}&bar={bar}&limit=100&after={after}"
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
        time.sleep(0.1)
    out = [rows[k] for k in sorted(rows) if START <= k < END]
    cale.write_text(json.dumps(out))
    return out


def ruleaza(c, cost):
    bani, cant, operatii, varf, scadere = 1000.0, 0.0, 0, 1000.0, 0.0
    for i in range(48, len(c)):
        pret = c[i][4]
        if not cant and pret > max(x[2] for x in c[i - 48:i]):
            cant, bani, operatii = bani * (1 - cost) / pret, 0.0, operatii + 1
        elif cant and pret < min(x[3] for x in c[i - 24:i]):
            bani, cant, operatii = cant * pret * (1 - cost), 0.0, operatii + 1
        total = bani + cant * pret
        varf = max(varf, total)
        scadere = max(scadere, 1 - total / varf)
    return total, operatii, 100 * scadere


def main():
    folder = Path(sys.argv[1])
    for bar in ("15m", "1H"):
        print(f"\n{bar}")
        for pair in ("BTC-USDT", "ETH-USDT"):
            c = descarca(pair, bar, folder)
            print(f"  {pair}: {len(c)} lumânări; cumperi și ții: 1000 -> {1000 * c[-1][4] / c[48][4]:.0f}")
            for cost in (0.0012, 0.0025, 0.0):
                total, n, dd = ruleaza(c, cost)
                print(f"    cost {cost * 100:.2f}%: 1000 -> {total:6.0f}  operațiuni {n:5d}  scădere {dd:4.1f}%")


if __name__ == "__main__":
    main()
