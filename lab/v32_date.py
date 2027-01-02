"""Date noi pentru V3.2: volumul cumpărătorilor agresivi și numărul de tranzacții, zilnic. Folosire: python3 lab/v32_date.py"""
import re

import pandas as pd

import v27_date as D
from v28_confirmare import NEW, ROOT, frame, pull

COLS, NAMES = [0, 7, 8, 10], ["ts", "qvol", "n", "buy"]


def one(s):
    keys = [k for k in D.listing(f"{ROOT}monthly/klines/{s}/1d/", "file") if "2020-10" <= k[-11:-4] <= "2026-12"]
    parts = [D.read(k, COLS) for k in keys]
    if keys and keys[-1][-11:-4] == "2026-11":               # decembrie apare întâi pe zile
        days = [k for k in D.listing(f"{ROOT}daily/klines/{s}/1d/", "file") if "2026-12-01" <= k[-14:-4] <= "2026-12-31"]
        for k in days:
            try:
                parts.append(D.read(k, COLS))
            except Exception:                                # fișiere goale la contractele moarte
                pass
    return frame(parts, s, NAMES)


if __name__ == "__main__":
    syms = [p.split("/")[-2] for p in D.listing(ROOT + "monthly/klines/", "dir")]
    d = pull(one, [s for s in syms if re.fullmatch(r"[A-Z0-9]+USDT", s)]).drop_duplicates(["sym", "ts"])
    d.to_pickle(NEW / "flux.pkl")
    print(d.sym.nunique(), "contracte,", len(d), "rânduri,", d.ts.min().date(), d.ts.max().date())
