"""Verifică istoricul și îl separă în date de lucru și date complete.

lucru/   = până la START_FINAL; singurele folosite la etapa 3
complet/ = tot istoricul; se folosește abia la testul final din etapa 4
"""

import sys
from pathlib import Path

import pandas as pd

START_FINAL = pd.Timestamp("2026-07-01", tz="UTC")
DATA = Path(sys.argv[1] if len(sys.argv) > 1 else "/freqtrade/user_data/data")
SRC = DATA / "myokx"
STEP = {"15m": pd.Timedelta("15min"), "1h": pd.Timedelta("1h"), "4h": pd.Timedelta("4h"), "1d": pd.Timedelta("1d")}


def check(df: pd.DataFrame, step: pd.Timedelta) -> dict:
    d = df["date"]
    diff = d.diff().dropna()
    gaps = diff[diff > step]
    body = df[["open", "close"]]
    bad = (df["high"] < body.max(axis=1)) | (df["low"] > body.min(axis=1)) | (df[["open", "high", "low", "close"]] <= 0).any(axis=1)
    return {
        "lumanari": len(df),
        "din": d.iloc[0].strftime("%Y-%m-%d"),
        "pana": d.iloc[-1].strftime("%Y-%m-%d %H:%M"),
        "lipsa": int((gaps / step - 1).sum()),
        "gol_max_h": round(gaps.max() / pd.Timedelta("1h"), 1) if len(gaps) else 0,
        "duplicate": int(d.duplicated().sum()),
        "neordonate": int((diff < pd.Timedelta(0)).sum()),
        "invalide": int(bad.sum()),
        "volum_zero_%": round(100 * (df["volume"] == 0).mean(), 2),
        "salt_max_%": round(100 * df["close"].pct_change().abs().max(), 1),
        "NaN": int(df.isna().sum().sum()),
    }


def main() -> None:
    rows, data = {}, {}
    for f in sorted(SRC.glob("*.feather")):
        pair, tf = f.stem.rsplit("-", 1)
        df = data[pair, tf] = pd.read_feather(f)
        rows[f.stem] = check(df, STEP[tf])
    print(pd.DataFrame(rows).to_string())

    print("\n1h refăcut din 15m, față de 1h de la bursă (ore complete, diferență de închidere > 0,01%):")
    for pair in sorted({p for p, _ in data}):
        q = data[pair, "15m"].set_index("date")["close"]
        r = q.resample("1h").agg(["last", "count"])
        j = r[r["count"] == 4].join(data[pair, "1h"].set_index("date")["close"], how="inner")
        print(f"  {pair}: {(((j['last'] / j['close']) - 1).abs() > 1e-4).sum()} din {len(j)}")

    print("\n4h refăcut din 15m (ferestre complete, diferență de închidere > 0,01%):")
    for pair in sorted({p for p, tf in data if tf == "4h"}):
        r = data[pair, "15m"].set_index("date")["close"].resample("4h").agg(["last", "count"])
        j = r[r["count"] == 16].join(data[pair, "4h"].set_index("date")["close"], how="inner")
        print(f"  {pair}: {(((j['last'] / j['close']) - 1).abs() > 1e-4).sum()} din {len(j)}")

    for coin in ("BTC", "ETH"):
        if (f"{coin}_EUR", "1h") in data and (f"{coin}_USDT", "1h") in data:
            a, b = (data[f"{coin}_{q}", "1h"].set_index("date")["close"].pct_change() for q in ("EUR", "USDT"))
            print(f"  corelație orară {coin} EUR/USDT: {a.corr(b):.3f}")

    print("\nRandament și scădere maximă pe an (închideri 1h):")
    for (pair, tf), df in data.items():
        if tf != "1h":
            continue
        s = df.set_index("date")["close"]
        s = s[s.index < START_FINAL]
        for y, g in s.groupby(s.index.year):
            print(f"  {pair} {y}: {100 * (g.iloc[-1] / g.iloc[0] - 1):+.0f}%  max {100 * (g / g.cummax() - 1).min():.0f}%")

    for name, end in (("complet", None), ("lucru", START_FINAL)):
        out = DATA / name
        out.mkdir(exist_ok=True)
        for (pair, tf), df in data.items():
            part = df if end is None else df[df["date"] < end].reset_index(drop=True)
            part.to_feather(out / f"{pair}-{tf}.feather", compression="lz4")
    w = [pd.read_feather(p)["date"].max() for p in (DATA / "lucru").glob("*.feather")]
    assert max(w) < START_FINAL
    print(f"\nDate de lucru: ultima lumânare {max(w)}. Test final: de la {START_FINAL:%Y-%m-%d}.")


if __name__ == "__main__":
    main()
