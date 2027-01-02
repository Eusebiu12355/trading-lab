"""V2.8, reguli înghețate la 2027-01-02: primele 20 de perpetuale după volum (30 de zile), cumpără cele mai puternice 5 și
vinde cele mai slabe 5 pe ferestre de 7, 14 și 30 de zile (media), zilnic; mărime după volatilitate 20% pe an, fără levier.

Folosire: python3 lab/v28.py   (contul 2021 - iun 2026; toate aceste date au fost deja văzute)
"""
import json
import warnings

import pandas as pd

import v27 as V
from v28_rezistenta import m, mom, target

warnings.filterwarnings("ignore")
END = V.TEST[1]


def report(name, a):
    d = target(mom((7, 14, 30)))
    s, c = V.stats(d, a, END), V.usd(d, a, END)
    win, loss = c.profit.clip(lower=0).sum(), c.profit.clip(upper=0).sum()
    r = {"de la": a, "pana la": END, "sold": c.sold.iloc[-1], "profit_net": c.sold.iloc[-1] - 1000, "zile_plus_usd": win,
         "zile_minus_usd": loss, "profit_factor_zile": -win / loss, "din_pret": c.pret.sum(), "din_finantare": c.finantare.sum(),
         "comision_si_alunecare": c.costuri.sum(), **s}
    print(name, json.dumps({k: round(float(v), 5) if not isinstance(v, str) else v for k, v in r.items()}, ensure_ascii=False))
    return c, r


if __name__ == "__main__":
    full, r1 = report("2021-2026H1", "2021-01-01")
    part, r2 = report("2024-2026H1", "2024-01-01")
    full.round(4).to_csv(V.REP / "v28_cont.csv", index_label="zi")
    (V.REP / "v28.json").write_text(json.dumps([r1, r2], indent=1, default=float))
    btc = 1000 * m.px.BTCUSDT.loc["2021":END] / m.px.BTCUSDT.loc["2020-12-31"]
    pd.DataFrame({"v28": full.sold, "btc": btc}).iloc[::5].round(1).to_json(V.REP / "v28_grafic.json", orient="split", date_format="iso")
