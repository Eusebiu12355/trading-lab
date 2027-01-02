"""Încercări de a strica V3.1 (respinsă). Explorare pe date văzute. Folosire: python3 lab/v31_rezistenta.py"""
import json

import v31 as Y
from v31 import A, B, MID2, N, V, X

m = V.Market(B)
base = X.signals(m, False)
I = Y.ideas(m)
h, xv = I["H aproape de maxim"], I["XV impuls/volatilitate"]
xvn = lambda n: V.spread(m, (m.px / m.px.shift(n) - 1) / m.sd)  # noqa: E731
hn = lambda n: V.spread(m, m.px / m.px.rolling(n, min_periods=int(.75 * n)).max())  # noqa: E731
run = lambda w, k=1.0: V.run(w, m.ret, m.fund, m.cost, k)  # noqa: E731
w0, w = Y.book(m, base), Y.book(m, base + [h, xv])
late = (V.stats(run(w0), A, B), V.stats(run(w), A, B))
risk = run(w0).net.loc[A:B].std() / run(w).net.loc[A:B].std()
pnl = (w.shift(1) * (m.ret - m.fund.fillna(0))).loc[A:B].sum().sort_values()
ten = list(pnl.tail(10).index)
pnl0 = (w0.shift(1) * (m.ret - m.fund.fillna(0))).loc[A:B].sum().sort_values()
ten0 = list(pnl0.tail(10).index)
zero = lambda x, c: x.assign(**{k: 0.0 for k in c})  # noqa: E731
print("expunere medie", round(late[0]["expunere"], 2), round(late[1]["expunere"], 2), "| risc V2.9b/V3.1", round(risk, 2))
T = {"V2.9b": run(w0), "V3.1": run(w), "V3.1 la riscul V2.9b": run(w * risk), "V3.1 o zi întârziere": run(w.shift(1).fillna(0)),
     "V3.1 costuri x3": run(w, 3.0), "numai +H": run(Y.book(m, base + [h])), "numai +XV": run(Y.book(m, base + [xv])),
     "XV 14": run(Y.book(m, base + [h, xvn(14)])), "XV 60": run(Y.book(m, base + [h, xvn(60)])),
     "H 60": run(Y.book(m, base + [hn(60), xv])), "H 180": run(Y.book(m, base + [hn(180), xv])),
     "V3.1 fără top 10 monede": run(zero(w, ten)), "V2.9b fără top 10 monede": run(zero(w0, ten0))}
out = {}
for n, d in T.items():
    s, b, h2 = V.stats(d, A, B), V.stats(d, MID2, B), V.stats(d, "2026-07-01", B)["total"]
    out[n] = {"tot": s, "2025-26": b, "iul_dec_26": h2, "ani": N.years(d)}
    print(f"{n:26} sold {1000 * (1 + s['total']):6.0f} {100 * s['zi']:.3f}%/zi Sh {s['sharpe']:.2f} DD {100 * s['dd']:.0f}% | 25-26 {100 * b['zi']:+.3f}%/zi Sh {b['sharpe']:+.2f} DD {100 * b['dd']:.0f}% | iul-dec {100 * h2:+.1f}%")
print("top 10:", ten)
(V.REP / "v31_rezistenta.json").write_text(json.dumps(out, indent=1, default=float))
