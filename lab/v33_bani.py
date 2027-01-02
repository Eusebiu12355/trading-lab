"""V3.3 în dolari: de unde vin banii, 2021-2026. Folosire: python3 lab/v33_bani.py"""
import numpy as np
import pandas as pd

import v27 as V
import v30 as X
import v31 as Y
import v33 as Z

m = V.Market(X.B)
c = V.run(Y.book(m, X.signals(m, False)), m.ret, m.fund, m.cost).loc["2021":]
px = pd.read_pickle(Z.F).ffill()
e = Z.net(px, Z.sleeves(px)["E1 trend"]).reindex(c.index).fillna(0)
p, tot, rows = np.array([500.0, 500.0]), dict.fromkeys(("crypto pret", "crypto finantare", "crypto taxe", "clasic pret", "clasic taxe", "mutare"), 0.0), []
for day, a, b in zip(c.index, c.itertuples(), e.itertuples()):
    if day.day == 1:
        fee = np.abs(p - p.sum() / 2).sum() * 0.001
        tot["mutare"] -= fee
        p = np.full(2, (p.sum() - fee) / 2)
    for k, x in (("crypto pret", p[0] * a.gross), ("crypto finantare", p[0] * a.funding), ("crypto taxe", -p[0] * a.fees), ("clasic pret", p[1] * b.gross), ("clasic taxe", -p[1] * b.fees)):
        tot[k] += x
    p = p * (1 + np.array([a.net, b.net]))
    rows.append((day, p.sum()))
print({k: round(v) for k, v in tot.items()}, "sold", round(p.sum(), 2), "verificare", round(1000 + sum(tot.values()) - p.sum(), 6))
pd.DataFrame(rows, columns=["zi", "sold"]).round(2).to_csv(V.REP / "v33_cont.csv", index=False)
