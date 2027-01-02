"""V2.9 cu o singură carte (treapta A din v30.py) la mai multe leviere. Informativ, după ce rezultatele au fost văzute."""
import json

import v27 as V
import v30 as X

m = V.Market(X.B)
w = X.book(m, "A")
out = {}
for lev in (1.0, 1.5, 2.0, 3.0):
    d, dead, worst = X.levered(m, w, lev)
    s, h2 = V.stats(d, X.A, X.B), V.stats(d, "2026-07-01", X.B)["total"]
    y = X.N.years(d)
    out[lev] = {**s, "ani": y, "iul_dec_2026": h2, "lichidat": str(dead), "cea_mai_rea_zi": worst}
    print(f"x{lev} sold {1000 * (1 + s['total']):.0f} zi {100 * s['zi']:.3f}% DD {100 * s['dd']:.0f}% cost {V.usd(d, X.A, X.B).costuri.sum():.0f} 2022 {100 * y['2022']:.0f}% "
          f"iul-dec26 {100 * h2:+.1f}% cel mai rău moment {100 * worst:.0f}% lichidat {dead}")
x2 = V.stats(V.run(w, m.ret, m.fund, m.cost, 2.0), X.A, X.B)
lag = V.stats(V.run(w.shift(1).fillna(0), m.ret, m.fund, m.cost), X.A, X.B)
print("x1 costuri duble", round(1000 * (1 + x2["total"])), "| o zi întârziere", round(1000 * (1 + lag["total"])))
(V.REP / "v30_levier.json").write_text(json.dumps(out, indent=1, default=float))
