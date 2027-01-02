"""Raportul colorat (HTML) al versiunilor V2.6-V2.9. Folosire: python3 lab/v29_raport.py [DOSAR_ARHIVA_V2.6]"""
import json
import sys
from pathlib import Path

import pandas as pd

import v27 as V
import v29 as N                                             # mută V.DATA pe datele complete

V.TEST = (V.TEST[0], N.B)
import v28_rezistenta as R  # noqa: E402

LUNI = "ian feb mar apr mai iun iul aug sep oct noi dec".split()
m = R.m


def nr(x, d=0):
    return f"{x:,.{d}f}".replace(",", " ").replace(".", ",").replace(" ", ".")


def money(x, sign=True):
    return ("+" if x > 0 and sign else "−" if x < 0 else "") + nr(abs(x)) + " $"


def pct(x, d=1):
    return ("+" if x > 0 else "−" if x < 0 else "") + nr(abs(100 * x), d) + "%"


def zi(t):
    t = pd.Timestamp(t)
    return f"{t.day} {LUNI[t.month - 1]} {t.year}"


def cls(x):
    return "plus" if x > 0 else "minus" if x < 0 else ""


def account(d, a=N.A, b=N.B):
    s, c = V.stats(d, a, b), V.usd(d, a, b)
    return {"a": a, "b": b, "sold": c.sold.iloc[-1], "pret": c.pret.sum(), "fin": c.finantare.sum(), "cost": c.costuri.sum(),
            "zi": s["zi"], "dd": s["dd"], "cont": c, "x2": None}


P = N.families(V.Market(N.B))
m.rank = m.vol.where(m.vol > 0).rolling(30, min_periods=30).mean().where(m.px.notna()).rank(axis=1, ascending=False)
var = V.variants(m)
v27 = V.combine({n: V.result(m, *var[n]) for n in json.loads((V.REP / "alegere.json").read_text())["alese"]})
v29 = V.combine({k: P[k] for k in json.loads((V.REP / "v29.json").read_text())["aleasa"]})
acc = {"V2.7": account(v27), "V2.8": account(R.target(R.mom((7, 14, 30)))), "V2.9": account(v29)}
if len(sys.argv) > 1:
    s = pd.read_csv(Path(sys.argv[1]) / "results.csv")
    s = s[(s.model == "both") & (s.exposure == 1) & (s.depth == 1) & (s.slip_bps == 1) & (s.fees_mode == "normal") & (s.period == "all")].iloc[0]
    acc = {"V2.6": {"a": "2024-01-01", "b": "2026-12-31", "sold": s.end, "pret": s.price_pnl, "fin": s.funding, "cost": -s.fees - s.slip,
                    "zi": s.daily / 100, "dd": s.dd / 100}, **acc}
NOTE = {"V2.6": "Merge doar dacă toate intrările se execută la prețul cerut. Cu ordine la piață: 603 $.",
        "V2.7": "A picat la test: +13,7% într-un an, sub nota cerută.",
        "V2.8": "Respinsă: −13,7% pe ultimele 6 luni, date noi.",
        "V2.9": "Nouă. Aleasă pe date deja văzute, deci încă nedovedită."}
best = acc["V2.9"]
c = best["cont"]
btc = m.px.BTCUSDT.loc[N.A:N.B] / m.px.BTCUSDT.loc["2020-12-31"] * 1000
btc24 = m.px.BTCUSDT.loc[N.B] / m.px.BTCUSDT.loc["2023-12-31"] * 1000
h2 = V.stats(v29, "2026-07-01", N.B)


def bridge(x):
    """Scara banilor: 1.000, preț, finanțare, costuri, sold."""
    steps, lvl = [("Ai pus", 0, 1000, "start", "1.000 $")], 1000.0
    for t, v, k in (("Din preț", x["pret"], "pret"), ("Din finanțare", x["fin"], "fin"), ("Taxe și alunecare", x["cost"], "cost")):
        steps.append((t, min(lvl, lvl + v), abs(v), k, money(v)))
        lvl += v
    steps.append(("Ai avea", 0, x["sold"], "final", nr(x["sold"]) + " $"))
    top = max(a + b for _, a, b, _, _ in steps)
    return "".join(f'<div class="st"><span>{t}</span><div class="rail"><i class="{k}" style="left:{100 * a / top:.1f}%;width:{max(100 * b / top, .8):.1f}%"></i></div>'
                   f'<b class="{"" if k in ("start", "final") else cls(1 if txt[0] == "+" else -1)}">{txt}</b></div>' for t, a, b, k, txt in steps)


def chart():
    W, H, L, R_, T, B = 720, 330, 52, 12, 14, 28
    s, b = c.sold.iloc[::4], btc.iloc[::4]
    top, n = max(s.max(), b.max()) * 1.05, len(s)
    X, Y = (lambda i: L + i / (n - 1) * (W - L - R_)), (lambda v: T + (1 - v / top) * (H - T - B))
    path = lambda z: "".join(f"{'L' if i else 'M'}{X(i):.1f} {Y(v):.1f}" for i, v in enumerate(z))  # noqa: E731
    g = "".join(f'<line x1="{L}" x2="{W - R_}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="{"unu" if v == 1000 else ""}"/><text x="{L - 8}" y="{Y(v) + 4:.1f}" text-anchor="end">{nr(v)}</text>'
                for v in range(0, int(top), 1000))
    g += "".join(f'<text x="{X(i):.1f}" y="{H - 6}">{t.year}</text>' for i, t in enumerate(s.index) if i == 0 or t.year != s.index[i - 1].year)
    return (f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Soldul V2.9 față de BTC">{g}<path d="{path(s)}L{X(n - 1):.1f} {Y(0):.1f}L{X(0):.1f} {Y(0):.1f}Z" class="arie"/>'
            f'<path d="{path(b)}" class="btc"/><path d="{path(s)}" class="v"/></svg>')


def yearly():
    rows, start = "", 1000.0
    for y, g in c.groupby(c.index.year):
        e = g.sold.iloc[-1]
        rows += (f'<tr><th>{y}</th><td class="{cls(g.pret.sum())}">{money(g.pret.sum())[:-2]}</td><td class="{cls(g.finantare.sum())}">{money(g.finantare.sum())[:-2]}</td>'
                 f'<td class="taxa">{money(g.costuri.sum())[:-2]}</td><td class="{cls(e - start)}"><b>{money(e - start)[:-2]}</b><small>{pct(e / start - 1)}</small></td><td><b>{nr(e)}</b></td></tr>')
        start = e
    return rows


def heat():
    r = v29.net.loc[N.A:N.B]
    q = r.groupby([r.index.year, r.index.month]).apply(lambda g: (1 + g).prod() - 1)
    out = "<tr><th></th>" + "".join(f"<th>{x}</th>" for x in LUNI) + "</tr>"
    for y in sorted(set(q.index.get_level_values(0))):
        out += f"<tr><th>{y}</th>"
        for k in range(1, 13):
            v = q[(y, k)]
            a = min(abs(v) / 0.15, 1) * 0.75 + 0.12
            out += f'<td style="background:rgba({"14,138,95" if v >= 0 else "209,67,91"},{a:.2f})" class="{"alb" if a > .55 else ""}">{"+" if v > 0 else "−" if v < 0 else ""}{nr(abs(100 * v))}</td>'
        out += "</tr>"
    return out, int((q > 0).sum()), len(q)


def card(n, x):
    return (f'<article class="{"nou" if n == "V2.9" else ""}"><h3>{n}</h3><p class="per">{zi(x["a"])} – {zi(x["b"])}</p><p class="mare">1.000 $ <span>au ajuns la</span> <b>{nr(x["sold"])} $</b></p>'
            f'<dl><div><dt>Profit curat</dt><dd class="{cls(x["sold"] - 1000)}">{money(x["sold"] - 1000)}</dd></div><div><dt>Taxe și alunecare</dt><dd class="taxa">{money(x["cost"])}</dd></div>'
            f'<div><dt>Pe zi, compus</dt><dd>{pct(x["zi"], 3)}</dd></div><div><dt>Cea mai mare scădere</dt><dd class="minus">−{nr(100 * x["dd"])}%</dd></div></dl><p class="nota">{NOTE[n]}</p></article>')


table, good, allm = heat()
need = 1000 * 1.001 ** len(c)
html = f"""<!doctype html><html lang="ro"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Raport Crypto Quant Lab</title><style>
:root{{--ink:#16213e;--mut:#5c6780;--line:#dde3ee;--bg:#eef3fb;--g:#0b7d55;--r:#c8324d;--y:#a86200;--b:#2a66d9;--v:#7350cf}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 system-ui,sans-serif;font-variant-numeric:tabular-nums}}main{{max-width:760px;margin:auto;padding-bottom:40px}}
.top{{background:var(--ink);color:#fff;padding:30px 20px 26px}}.top p{{margin:0;color:#b9c5e2}}.top h1{{font-size:25px;line-height:1.15;margin:4px 0 20px}}
.hero{{display:grid;grid-template-columns:auto auto 1fr;align-items:end;gap:14px}}.hero b{{display:block;font-size:28px;line-height:1.1;white-space:nowrap}}.hero .e b{{color:#5fe0ab;font-size:42px}}.hero i{{font-style:normal;font-size:26px;color:#7f8fb8;padding-bottom:6px}}.hero span{{color:#b9c5e2;font-size:14px}}
.trei{{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-top:22px}}.trei div{{border-radius:12px;padding:12px;color:#fff}}.trei b{{display:block;font-size:20px;white-space:nowrap}}.trei span{{font-size:13px}}.k1{{background:#0b7d55}}.k2{{background:#a86200}}.k3{{background:#b52d46}}
section{{background:#fff;padding:22px 20px;margin-top:12px}}h2{{font-size:21px;margin:0 0 4px}}section>p{{margin:0 0 14px;color:var(--mut)}}
.st{{display:grid;grid-template-columns:118px 1fr 84px;gap:10px;align-items:center;padding:7px 0;font-size:15px}}.st b{{text-align:right;white-space:nowrap}}.rail{{position:relative;height:26px;background:#f2f5fb;border-radius:6px}}.rail i{{position:absolute;top:0;bottom:0;border-radius:6px}}
.start{{background:#98a5c4}}.pret{{background:#12a06d}}.fin{{background:var(--v)}}.cost{{background:#e59220}}.final{{background:var(--b)}}.plus{{color:var(--g)}}.minus{{color:var(--r)}}.taxa{{color:var(--y)}}
svg{{width:100%;height:auto;display:block}}svg line{{stroke:#e7ecf5}}svg .unu{{stroke:#98a5c4}}svg text{{font-size:13px;fill:var(--mut)}}.v{{fill:none;stroke:var(--b);stroke-width:3}}.btc{{fill:none;stroke:#98a5c4;stroke-width:2}}.arie{{fill:rgba(42,102,217,.1)}}
.leg{{display:flex;flex-wrap:wrap;gap:6px 18px;margin-bottom:8px;font-size:14px}}.leg i{{display:inline-block;width:18px;height:4px;border-radius:2px;margin-right:6px;vertical-align:middle}}
.scroll{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;font-size:14px}}.ani td,.ani th{{padding:9px 6px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}}.ani th:first-child{{text-align:left}}.ani thead th{{color:var(--mut);font-weight:500}}.ani small{{display:block}}
.luni td,.luni th{{padding:0;height:30px;text-align:center;font-size:12px;border:2px solid #fff;border-radius:6px}}.luni th{{color:var(--mut);font-weight:500}}.alb{{color:#fff}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px}}article{{border:1px solid var(--line);border-radius:14px;padding:16px}}article.nou{{border:2px solid var(--b)}}h3{{margin:0;font-size:20px}}.per{{margin:0;color:var(--mut);font-size:14px}}.mare{{margin:10px 0;font-size:18px}}.mare span{{color:var(--mut);font-size:15px}}.mare b{{font-size:25px}}
dl{{margin:0}}dl div{{display:flex;justify-content:space-between;padding:5px 0;border-top:1px solid var(--line)}}dt{{color:var(--mut)}}dd{{margin:0;font-weight:700}}.nota{{margin:10px 0 0;font-size:14px}}
.tinta{{display:grid;grid-template-columns:118px 1fr 84px;gap:10px;align-items:center;font-size:15px;padding:6px 0}}.tinta b{{text-align:right}}.avert{{background:#fff3df}}.avert>p{{color:var(--ink);margin:6px 0 0}}
</style><main>
<div class="top"><p>Crypto Quant Lab, versiunea V2.9</p><h1>{zi(N.A)} – {zi(N.B)}</h1><div class="hero"><div><span>Ai pus</span><b>1.000 $</b></div><i>→</i><div class="e"><span>Ai avea</span><b>{nr(best["sold"])} $</b></div></div>
<div class="trei"><div class="k1"><b>{money(best["sold"] - 1000)}</b><span>profit curat</span></div><div class="k2"><b>{money(best["cost"])}</b><span>taxe și alunecare</span></div><div class="k3"><b>−{nr(100 * best["dd"])}%</b><span>cea mai mare scădere</span></div></div></div>
<section class="avert"><h2>Citește asta întâi</h2><p>E o simulare pe trecut. V2.9 a fost aleasă după ce văzusem deja toți acești ani, deci cifrele sunt prea frumoase. La fel arăta și V2.8, apoi a pierdut 13,7% pe date noi. Fără bani reali.</p></section>
<section><h2>Cum s-au făcut banii</h2><p>Tot câștigul s-a reinvestit. Fără levier.</p>{bridge(best)}</section>
<section><h2>Drumul banilor</h2><div class="leg"><span><i style="background:var(--b)"></i>V2.9: {nr(best["sold"])} $</span><span><i style="background:#98a5c4"></i>Doar ții BTC: {nr(btc.iloc[-1])} $</span></div>{chart()}</section>
<section><h2>An cu an, în dolari</h2><p>Pornești cu 1.000 $. Fiecare an continuă cu soldul anului trecut.</p><div class="scroll"><table class="ani"><thead><tr><th>An</th><th>Preț</th><th>Finanț.</th><th>Taxe</th><th>Profit</th><th>Sold</th></tr></thead>{yearly()}</table></div></section>
<section><h2>Lună cu lună, în %</h2><p>{good} luni pe plus din {allm}. Ultimele 6 luni la un loc: {pct(h2["total"])}.</p><div class="scroll"><table class="luni">{table}</table></div></section>
<section><h2>Cât mai e până la țintă</h2><p>Ținta de 0,1% pe zi, compus, pe aceeași perioadă.</p><div class="tinta"><span>V2.9</span><div class="rail"><i class="final" style="left:0;width:{100 * best["sold"] / need:.1f}%"></i></div><b>{nr(best["sold"])} $</b></div><div class="tinta"><span>Ținta 0,1%/zi</span><div class="rail"><i class="start" style="left:0;width:100%"></i></div><b>{nr(need)} $</b></div><p style="margin:8px 0 0">V2.9 face {pct(best["zi"], 3)} pe zi.</p></section>
<section><h2>Toate versiunile</h2><p>V2.6 are altă perioadă, mai scurtă. „Doar ții BTC” a dat {nr(btc24)} $ din 2024 și {nr(btc.iloc[-1])} $ din 2021.</p><div class="cards">{"".join(card(n, acc[n]) for n in reversed(acc))}</div></section>
<section><h2>Ce înseamnă cuvintele</h2><p style="margin:6px 0 0"><b>Finanțare:</b> bani plătiți zilnic între traderi, pe contracte fără termen. <b>Taxe și alunecare:</b> 0,05% comision Kraken la fiecare ordin, plus 0,02–0,05% pentru că prețul fuge puțin (V2.6 plătește mai puțin, cu ordine la preț fix). <b>Scădere:</b> cât ai fi pierdut din vârf până jos.</p></section></main></html>"""
(V.REP / "raport.html").write_text(html)
for n, x in acc.items():
    print(n, x["a"], "->", x["b"], "sold", round(x["sold"]), "pret", round(x["pret"]), "fin", round(x["fin"]), "cost", round(x["cost"]), f"zi {100 * x['zi']:.3f}% dd {100 * x['dd']:.1f}%",
          "| suma:", round(1000 + x["pret"] + x["fin"] + x["cost"] - x["sold"], 2))
print("V2.9 iul-dec 2026:", f"{h2['total']:+.1%}", "| btc", round(btc.iloc[-1]), round(btc24), "| tinta", round(need))
