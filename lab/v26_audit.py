"""Auditul V2.6 (arhiva utilizatorului). Folosire: python3 lab/v26_audit.py DOSARUL_CU_ARHIVA

Reface contul "both" din quotes.csv cu funcția lor de simulare. Ratele orare Kraken lipsesc din arhivă, deci finanțarea
e peste tot estimarea Binance (în original la 682 din 931 de tranzacții).
"""
import sys
import types
from pathlib import Path

import numpy as np
import pandas as pd

D = Path(sys.argv[1])
src = (D / "kraken.py").read_text()
i, j = src.index("for sym in ['XBT','ETH']:"), src.index("def funding(")
K = types.ModuleType("k26")
K.__file__ = str(D / "kraken.py")
exec(compile(src[:i] + "rates=[{},{}]\n" + src[j:].split("if __name__")[0], "kraken.py", "exec"), K.__dict__)
base = K.a.copy()
DAYS = pd.date_range("2024-01-01", "2026-12-31")


def end(**k):
    return K.sim(**k)


def rep(name, t, n=1096):
    e = t.end.iloc[-1]
    print(f"{name:44} {len(t):4} tranz  sold {e:7.0f}  {100 * ((e / 1000) ** (1 / n) - 1):+.4f}%/zi  DD {K.summary(t)[-1]:.1f}%")


t = end()
rep("refăcut, ca în V2.6 (original 2053)", t)
print("   ordine maker: intrări 100%%, ieșiri %.0f%%; zile fără nicio tranzacție: %.0f%%" % (
    100 * t.maker_exit.mean(), 100 * (1 - t.utc.str[:10].nunique() / 1096)))
for y, g in t.groupby(t.utc.str[:4]):
    print(f"   {y}: {g.end.iloc[-1] / g.start.iloc[0] - 1:+.1%} ({len(g)} tranz)")
rep("umplere mai grea (trece de limită cu 0,03%)", end(depth=3))
rep("umplere mai grea (0,05%)", end(depth=5))
rep("toate ordinele taxate taker 0,05%", end(kind="taker"))

# fără ordine limită: intră și iese la piață la deschiderea lumânării, 0,05% + 0,01% / 0,02%
for slip in (1, 2):
    b, free, m = 1000.0, "", 0
    for z in base.itertuples():
        if z.time_in <= free or not z.in_v > 0:
            continue
        r = z.d * (z.out_o / z.in_o - 1) - z.d * z.fund / z.in_o - 2 * (0.0005 + slip / 1e4)
        b, free, m = b * (1 + r), z.time_out, m + 1
    print(f"{f'totul la piață, 0,05% + 0,0{slip}% alunecare':44} {m:4} tranz  sold {b:7.0f}  {100 * ((b / 1000) ** (1 / 1096) - 1):+.4f}%/zi")

# e noroc? 1) direcții la întâmplare pe aceleași ore; 2) reeșantionarea lunilor
rng = np.random.default_rng(1)
null = []
for _ in range(400):
    K.a = base.assign(d=rng.choice([-1.0, 1.0], len(base)))
    null.append(K.sim().end.iloc[-1])
K.a = base
null = np.array(null)
print(f"direcții la întâmplare: sold median {np.median(null):.0f}, 95% sub {np.quantile(null, .95):.0f}; "
      f"cât de des bat V2.6: {np.mean(null >= t.end.iloc[-1]):.1%}")
day = np.log(t.end / t.start).groupby(pd.to_datetime(t.utc).dt.floor("D")).sum().reindex(DAYS, fill_value=0).values
blocks = day[:1090].reshape(-1, 10)
boot = np.array([blocks[rng.integers(0, len(blocks), len(blocks))].sum() / 1090 for _ in range(5000)])
print("randament zilnic, interval 90%%: %.3f%% .. %.3f%%; șansa să fie sub 0: %.1f%%; Sharpe %.2f" % (
    100 * np.quantile(boot, .05), 100 * np.quantile(boot, .95), 100 * np.mean(boot <= 0), day.mean() / day.std() * 365 ** .5))
