"""Semnale pentru joacă (bani virtuali), trimise pe Telegram. Nu cumpără și nu vinde nimic.

Aceleași reguli ca TrendEMA și BreakoutDonchian pe 4h (ambele RESPINSE la validarea 2026 H1).
Fără fișiere de stare: poziția se reface de fiecare dată din ultimele lumânări.
Folosire: python3 lab/semnale.py [--status]
SINCE (ora ultimei rulări reușite, ISO) recuperează semnalele ratate din ultimele 24 de ore.
Scorul robotului: 10.000 virtuali de la START, comision și slippage 0,25% pe parte.
Scorul rămâne corect circa 4 luni de la START (cât istoric se încarcă).
"""

import json
import os
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "user_data" / "strategies"))
import risk  # noqa: E402

PAIRS = ("BTC-EUR", "ETH-EUR")
H4 = 4 * 3600 * 1000
DAY = 6 * H4
CAPITAL, FEE = 10_000, 0.0025
START = int(datetime(2026, 12, 27, tzinfo=timezone.utc).timestamp() * 1000)


def get(url, data=None):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": "trading-lab"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def candles(pair, pages=4):
    """Lumânări 4h închise, de la veche la nouă: (ts, open, high, low, close, volume)."""
    rows, after = {}, ""
    for _ in range(pages):
        data = get(f"https://eea.okx.com/api/v5/market/candles?instId={pair}&bar=4H&limit=300{after}")["data"]
        if not data:
            break
        for r in data:
            if r[8] == "1":
                rows[int(r[0])] = (int(r[0]), *map(float, r[1:6]))
        after = f"&after={data[-1][0]}"
    return [rows[k] for k in sorted(rows)]


def ema(values, n):
    out = [None] * len(values)
    out[n - 1] = sum(values[:n]) / n
    for i in range(n, len(values)):
        out[i] = out[i - 1] + 2 / (n + 1) * (values[i] - out[i - 1])
    return out


def atr(c, n=14):
    tr = [max(h - l, abs(h - p[4]), abs(l - p[4])) for p, (_, _, h, l, _, _) in zip(c, c[1:])]
    out = [float("nan")] * len(c)
    if len(tr) >= n:
        out[n] = sum(tr[:n]) / n
        for i in range(n + 1, len(c)):
            out[i] = (out[i - 1] * (n - 1) + tr[i - 1]) / n
    return out


def trend(c):
    close = [x[4] for x in c]
    fast, slow = ema(close, 20), ema(close, 100)
    up = [s is not None and f > s for f, s in zip(fast, slow)]
    entry = [i > 0 and slow[i - 1] is not None and up[i] and not up[i - 1] for i in range(len(c))]
    exit_ = [i > 0 and up[i - 1] and not up[i] for i in range(len(c))]
    return entry, exit_


def breakout(c):
    entry = [i >= 48 and c[i][4] > max(x[2] for x in c[i - 48:i]) for i in range(len(c))]
    exit_ = [i >= 24 and c[i][4] < min(x[3] for x in c[i - 24:i]) for i in range(len(c))]
    return entry, exit_


def replay(c, rule, start=400):
    """Întoarce (poziția sau None, evenimentele). Poziție = (preț, stop, ts).

    Eveniment = (index, tip, preț, poziția la care se referă).
    """
    entry, exit_ = rule(c)
    a, pos, events = atr(c), None, []
    for i in range(start, len(c)):
        ts, _, _, low, close, volume = c[i]
        if pos and low <= pos[1]:
            events.append((i, "STOP", pos[1], pos))
            pos = None
        elif pos and exit_[i]:
            events.append((i, "VINDE", close, pos))
            pos = None
        elif not pos and entry[i] and volume > 0:
            pos = (close, close * (1 - risk.stop_distance(a[i], close)), ts)
            events.append((i, "CUMPĂRĂ", close, pos))
    return pos, events


def num(x):
    return f"{x:,.0f}".replace(",", ".")


def size(pos):
    return risk.position_size(CAPITAL, 1 - pos[1] / pos[0])


def result(entry, price):
    return price * (1 - FEE) / (entry * (1 + FEE)) - 1


def report(data, status, since=None, now=None):
    """Textul mesajului sau "" dacă nu e nimic de spus."""
    last = max(c[-1][0] for c in data.values()) + H4      # închiderea ultimei lumânări
    now = now or last
    since = max(since, now - DAY) if since else last - H4
    status = status or (since - 8 * 3600_000) // DAY < (last - 8 * 3600_000) // DAY  # zilnic, 08:00 UTC
    signals, state, score = [], [], CAPITAL
    for pair, c in data.items():
        coin, price_now = pair.split("-")[0], c[-1][4]
        for name, rule in (("Trend", trend), ("Spargere", breakout)):
            pos, events = replay(c, rule)
            for i, kind, price, p in events:
                if kind != "CUMPĂRĂ" and p[2] + H4 >= START:
                    score += size(p) * result(p[0], price)
                closed_at = c[i][0] + H4
                if closed_at <= since:
                    continue
                late = f" (acum {round((now - closed_at) / 3600_000)} ore)" if now - closed_at >= H4 else ""
                if kind == "CUMPĂRĂ":
                    signals.append(f"🟢 Robotul A CUMPĂRAT {coin} la {num(price)} €{late}\n"
                                   f"   A pus {num(size(p))} € de joacă. Vinde dacă scade la {num(p[1])} € (stop). "
                                   f"[regula {name}]")
                else:
                    what = "🔴 Robotul A VÂNDUT" if kind == "VINDE" else "🛑 Robotul A VÂNDUT LA STOP"
                    signals.append(f"{what} {coin} la {num(price)} €{late}\n"
                                   f"   Rezultat: {100 * result(p[0], price):+.1f}%. [regula {name}]")
            if pos:
                if pos[2] + H4 >= START:
                    score += size(pos) * result(pos[0], price_now)
                state.append(f"• {coin} (regula {name}): cumpărat la {num(pos[0])} €, acum "
                             f"{100 * result(pos[0], price_now):+.1f}%. Vinde dacă scade la {num(pos[1])} €.")
            else:
                state.append(f"• {coin} (regula {name}): nu are nimic, așteaptă.")
    if not (signals or status):
        return ""
    when = datetime.fromtimestamp(last / 1000, ZoneInfo("Europe/Bucharest"))
    lines = [f"🤖 Robotul tău, {when:%d.%m, ora %H:%M}", *signals]
    if status:
        lines += ["", "Ce are acum:", *state, "",
                  "Prețuri: " + ", ".join(f"{p.split('-')[0]} {num(c[-1][4])} €" for p, c in data.items()),
                  f"💰 Banii de joacă ai robotului: {num(score)} € (a început cu {num(CAPITAL)} €)"]
    lines.append("Tu nu trebuie să faci nimic. Bani de joacă; regulile au picat la test.")
    return "\n".join(lines)


def send(text):
    token, chat = os.environ.get("TELEGRAM_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not token:
        print("Fără TELEGRAM_TOKEN: doar afișez.\n" + text)
        return
    api = f"https://api.telegram.org/bot{token}/"
    try:  # fără detalii la eroare: adresa conține token-ul
        if not chat:
            chat = get(api + "getUpdates")["result"][-1]["message"]["chat"]["id"]
            text += f"\n\nTELEGRAM_CHAT_ID = {chat} (pune-l ca secret în GitHub)"
        get(api + "sendMessage", urllib.parse.urlencode({"chat_id": chat, "text": text}).encode())
    except Exception as e:
        sys.exit(f"Telegram: trimiterea a eșuat ({type(e).__name__}). Ai scris /start botului? Token corect?")
    print("Trimis.")


def main():
    data = {p: candles(p) for p in PAIRS}
    for p, c in data.items():
        age = datetime.now(timezone.utc).timestamp() * 1000 - (c[-1][0] + H4)
        if len(c) < 500 or age > H4:
            sys.exit(f"Date incomplete sau vechi pentru {p}")
    since = os.environ.get("SINCE")
    since = since and datetime.fromisoformat(since.replace("Z", "+00:00")).timestamp() * 1000 - 120_000
    now = datetime.now(timezone.utc).timestamp() * 1000
    text = report(data, "--status" in sys.argv, since, now)
    if text:
        send(text)
    else:
        print("Niciun semnal nou.")


if __name__ == "__main__":
    main()
