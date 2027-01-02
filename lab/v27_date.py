"""Descarcă pentru V2.7 arhiva oficială Binance (perpetual USDT): 1 zi și finanțare pentru toate contractele, 1h pentru BTC/ETH.

Nimic după 2026-06 (test final păstrat). Folosire: python3 lab/v27_date.py [preturi|finantare]
"""
import io
import re
import sys
import time
import urllib.error
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

B = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
OUT = Path(__file__).resolve().parents[1] / "user_data" / "data" / "binance"
FIRST, LAST = "2020-10", "2026-06"


def get(url):
    for i in range(6):
        try:
            return urllib.request.urlopen(url, timeout=40).read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
        except OSError:
            pass
        time.sleep(2 ** i)
    raise RuntimeError(url)


def listing(prefix, tag):
    out, marker = [], ""
    while True:
        x = get(f"{B}?prefix={prefix}&delimiter=/&marker={marker}").decode()
        out += re.findall(r"<CommonPrefixes><Prefix>(.*?)</Prefix>" if tag == "dir" else r"<Key>([^<]*\.zip)</Key>", x)
        if "<IsTruncated>true" not in x:
            return out
        marker = re.search(r"<NextMarker>(.*?)</NextMarker>", x).group(1)


def read(key, cols):
    raw = get(f"{B}/{key}")
    z = zipfile.ZipFile(io.BytesIO(raw))
    d = pd.read_csv(z.open(z.namelist()[0]), header=None, low_memory=False)
    d = d[pd.to_numeric(d[0], errors="coerce").notna()].iloc[:, cols].astype(float)
    return d


def symbol(job):
    prefix, sym, cols, names = job
    keys = [k for k in listing(prefix, "file") if FIRST <= k[-11:-4] <= LAST]
    if not keys:
        return None
    d = pd.concat([read(k, cols) for k in keys])
    d.columns = names
    d["sym"] = sym
    return d


def grab(kind, name, syms, cols, names):
    f = OUT / name
    if f.exists():
        return print(name, "există")
    jobs = [(kind.format(s), s, cols, names) for s in syms]
    with ThreadPoolExecutor(48) as ex:
        parts = [d for d in ex.map(symbol, jobs) if d is not None]
    d = pd.concat(parts, ignore_index=True)
    d["ts"] = pd.to_datetime(d["ts"], unit="ms")
    d.drop_duplicates(["sym", "ts"]).to_pickle(f)
    print(name, len(parts), "simboluri", len(d), "rânduri", d.ts.min(), d.ts.max(), flush=True)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    root = "data/futures/um/monthly/"
    syms = [p.split("/")[-2] for p in listing(root + "klines/", "dir")]
    syms = [s for s in syms if re.fullmatch(r"[A-Z0-9]+USDT", s)]
    print(len(syms), "contracte USDT", flush=True)
    k = ["ts", "open", "high", "low", "close", "qvol"]
    part = sys.argv[1] if len(sys.argv) > 1 else "tot"      # preturi | finantare | tot
    if part != "finantare":
        grab(root + "klines/{}/1h/", "ore.pkl", ["BTCUSDT", "ETHUSDT"], [0, 1, 2, 3, 4, 7], k)
        grab(root + "klines/{}/1d/", "zile.pkl", syms, [0, 1, 2, 3, 4, 7], k)
    if part != "preturi":
        grab(root + "fundingRate/{}/", "finantare.pkl", syms, [0, 2], ["ts", "rate"])
