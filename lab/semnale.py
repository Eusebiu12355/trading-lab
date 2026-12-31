"""Semnale pentru joacă (bani virtuali), trimise pe Telegram. Nu cumpără și nu vinde nimic.

Roboți pe 4h, fiecare cu banii lui: Trend, Spargere, Elan (BTC, ETH). Regulile au PICAT la test.
Forex și Levier pe 15 minute sunt în fx15.py (netestați pe termen lung).
Fără fișiere de stare: poziția se reface de fiecare dată din ultimele lumânări.
Folosire: python3 lab/semnale.py [--status]
SINCE (ora ultimei rulări reușite, ISO) recuperează semnalele ratate din ultimele 24 de ore.
Scorul fiecărui robot: 10.000 virtuali de la START, comision și slippage 0,25% pe parte.
Scorul rămâne corect circa 4 luni de la START (cât istoric se încarcă).
"""

import json
import os
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "user_data" / "strategies"))
import risk  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent  # noqa: E402
import binar  # noqa: E402
import fx15  # noqa: E402
import demo15  # noqa: E402
import rapid  # noqa: E402
import turbo  # noqa: E402

PAIRS = ("BTC-EUR", "ETH-EUR")
FX = ("EURUSD", "GBPUSD")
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


def fx_candles(pair, now):
    """Lumânări 4h închise de pe Kraken (cel mult 720), în aceeași formă ca mai sus."""
    result = get(f"https://api.kraken.com/0/public/OHLC?pair={pair}&interval=240")["result"]
    rows = next(v for k, v in result.items() if k != "last")
    return [(r[0] * 1000, *map(float, (r[1], r[2], r[3], r[4], r[6]))) for r in rows if r[0] * 1000 + H4 <= now]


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


def elan(c):
    """Cumpără la o lumânare mare în sus care sparge maximul; stop 1,5 x ATR (lab/test_video.py)."""
    a, avg = atr(c), ema([x[4] for x in c], 200)
    entry, exit_ = [False] * len(c), [False] * len(c)
    for i in range(200, len(c)):
        _, _, high, low, close, _ = c[i]
        size_ = high - low
        if size_ > 0 and size_ >= 2 * a[i - 1]:                      # ATR dinaintea lumânării
            entry[i] = (close >= high - size_ / 4 and close > avg[i]
                        and close > max(x[2] for x in c[i - 20:i]))
            exit_[i] = close <= low + size_ / 4 and close < min(x[3] for x in c[i - 20:i])
    return entry, exit_, [x[4] - 1.5 * v for x, v in zip(c, a)]


ROBOTS = (("Trend", trend), ("Spargere", breakout), ("Elan", elan))


def replay(c, rule, start=400):
    """Întoarce (poziția sau None, evenimentele). Poziție = (preț, stop, ts).

    Eveniment = (index, tip, preț, poziția la care se referă).
    """
    entry, exit_, *stops = rule(c)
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
            stop = stops[0][i] if stops else close * (1 - risk.stop_distance(a[i], close))
            pos = (close, stop, ts)
            events.append((i, "CUMPĂRĂ", close, pos))
    return pos, events


def num(x):
    return f"{x:,.0f}".replace(",", ".")


def coin(pair):
    return f"{pair[:3]}/{pair[3:]}" if pair in FX else pair.split("-")[0]


def price(pair, x):
    return f"{x:.4f} $" if pair in FX else f"{x:.2f} €" if x < 500 else f"{num(x)} €"


def money(name, x):
    return f"{num(x)} {'$' if name == 'Forex' else '€'}"


def robots(pair):
    """(nume, regulă, prima lumânare). Forex pornește mai devreme: Kraken dă doar 720 de lumânări."""
    return [("Forex", trend, 200)] if pair in FX else [(n, r, 400) for n, r in ROBOTS]


def size(pos):
    return risk.position_size(CAPITAL, 1 - pos[1] / pos[0])


def result(entry, price):
    return price * (1 - FEE) / (entry * (1 + FEE)) - 1


def agent_part(data, decisions, since, price_of):
    """Agentul AI: (semnale noi, starea, banii)."""
    signals, state, total = [], [], CAPITAL
    words = {"buy": "🟢 cumpără", "sell": "🔴 vinde", "hold": "⏸ așteaptă"}
    for pair, c in data.items():
        mine = [d for d in decisions if d["pair"] == pair]
        if pair in FX:
            continue
        pos, closed, profit = agent.replay(mine, c)
        total += profit
        for d in mine:
            if d["ts"] > since:
                signals.append(f"🧠 Agentul AI {words[d['action']]} {coin(pair)} (la {price(pair, d['price'])})\n"
                               f"   De ce: {d['why']}")
        for ts, kind, at, p in closed:
            if ts > since and kind == "STOP":
                signals.append(f"🛑 Agentul AI A VÂNDUT LA STOP {coin(pair)} la {price(pair, at)}\n"
                               f"   Rezultat: {100 * result(p['price'], at):+.1f}%.")
        if pos:
            now_ = price_of[pair]
            total += risk.position_size(CAPITAL, 1 - pos["stop"] / pos["price"]) * result(pos["price"], now_)
            state.append(f"• Agent AI: are {coin(pair)}, cumpărat la {price(pair, pos['price'])}, acum "
                         f"{100 * result(pos['price'], now_):+.1f}%. Vinde dacă scade la {price(pair, pos['stop'])}.")
        else:
            state.append(f"• Agent AI: nu are {coin(pair)}, așteaptă.")
    return signals, state, total


def demo_part(demo, since, bot=demo15, name="15min"):
    """Robotul de 15 minute sau cel rapid: (operațiuni noi, starea, banii, cât ai avea dacă doar țineai)."""
    signals, state, total, hold = [], [], 0.0, 0.0
    for pair, c in demo.items():
        money_, qty, bought, ops = bot.replay(c, bot.START)
        total += money_ + qty * c[-1][4] * (1 - bot.COST)   # cât ai primi dacă ai vinde acum
        first = next((x[1] for x in c if x[0] >= bot.START), c[-1][4])
        hold += bot.CAPITAL * c[-1][4] / first
        for ts, kind, at, after, res in ops:
            if ts <= since:
                continue
            when = datetime.fromtimestamp(ts / 1000, ZoneInfo("Europe/Bucharest"))
            icon, verb = ("🟢", "A CUMPĂRAT") if kind == "CUMPĂRĂ" else ("🔴", "A VÂNDUT")
            signals.append(f"{icon} Robotul {name} {verb} {coin(pair)} la {price(pair, at)} ({when:%H:%M})"
                           + (f"\n   Rezultat: {100 * res:+.1f}%." if res is not None else ""))
        state.append(f"• {name}: are {coin(pair)}, cumpărat la {price(pair, bought)}." if qty
                     else f"• {name}: nu are {coin(pair)}, așteaptă.")
    return signals, state, total, hold


def binar_part(demo):
    """Opțiuni binare: (starea, linia de scor). Fără mesaj la fiecare pariu (sunt prea multe)."""
    profit, won, total = 0.0, 0, 0
    for c in demo.values():
        p, bets, _ = binar.replay(c)
        profit, won, total = profit + p, won + sum(b[3] for b in bets), total + len(bets)
    rate = f"{won} câștigate din {total}" if total else "încă niciun pariu"
    return [f"• Binar: {rate}."], f"   Binar (din 10.000): {num(binar.CAPITAL + profit)} €"


def fx_part(forex, since):
    """Forex și Levier pe 15m: (rezumatul tranzacțiilor noi, starea, liniile de scor)."""
    new, state, lines = [], [], []
    for name, (lev, capital) in fx15.BOTS.items():
        total, done = 0.0, []
        for pair, c in forex.items():
            money_, side, entry, trades = fx15.replay(c, lev, capital[pair])
            total += money_
            done += [t for t in trades if t[0] > since]
            way = {1: "pe urcare", -1: "pe coborâre"}.get(side)
            state.append(f"• {name}: {coin(pair)} {way}, de la {price(pair, entry)}." if side
                         else f"• {name}: {coin(pair)}, fără poziție.")
        if done:
            won = sum(t[3] > 0 for t in done)
            new.append(f"💱 {name}: {len(done)} tranzacții noi ({won} cu plus), {sum(t[3] for t in done):+.2f} $")
        lines.append(f"   {name} (din 10.000): {num(total)} $")
    return new, state, lines


def report(data, status, since=None, now=None, decisions=(), demo=None, forex=None, sol=None):
    """Textul mesajului sau "" dacă nu e nimic de spus."""
    last = max(c[-1][0] for c in data.values()) + H4      # închiderea ultimei lumânări
    now = now or last
    since = max(since, now - DAY) if since else last - H4
    status = status or (since - 8 * 3600_000) // DAY < (last - 8 * 3600_000) // DAY  # zilnic, 08:00 UTC
    signals, state, score = [], [], {name: CAPITAL for pair in data for name, _, _ in robots(pair)}
    for pair, c in data.items():
        what_, price_now = coin(pair), c[-1][4]
        for name, rule, first in robots(pair):
            pos, events = replay(c, rule, first)
            for i, kind, at, p in events:
                if kind != "CUMPĂRĂ" and p[2] + H4 >= START:
                    score[name] += size(p) * result(p[0], at)
                closed_at = c[i][0] + H4
                if closed_at <= since:
                    continue
                late = f" (acum {round((now - closed_at) / 3600_000)} ore)" if now - closed_at >= H4 else ""
                if kind == "CUMPĂRĂ":
                    signals.append(f"🟢 Robotul {name} A CUMPĂRAT {what_} la {price(pair, at)}{late}\n"
                                   f"   A pus {money(name, size(p))} de joacă. Vinde dacă scade la {price(pair, p[1])} (stop).")
                else:
                    what = f"🔴 Robotul {name} A VÂNDUT" if kind == "VINDE" else f"🛑 Robotul {name} A VÂNDUT LA STOP"
                    signals.append(f"{what} {what_} la {price(pair, at)}{late}\n"
                                   f"   Rezultat: {100 * result(p[0], at):+.1f}%.")
            if pos:
                if pos[2] + H4 >= START:
                    score[name] += size(pos) * result(pos[0], price_now)
                state.append(f"• {name}: are {what_}, cumpărat la {price(pair, pos[0])}, acum "
                             f"{100 * result(pos[0], price_now):+.1f}%. Vinde dacă scade la {price(pair, pos[1])}.")
            else:
                state.append(f"• {name}: nu are {what_}, așteaptă.")
    if decisions:
        new, mine, total = agent_part(data, decisions, since, {p: c[-1][4] for p, c in data.items()})
        signals += new
        state += mine
        score["Agent AI"] = total
    extra = []
    for bot, name in ((demo15, "15min"), (rapid, "Rapid")):
        if demo:   # aceleași lumânări de 15 minute
            new, mine, total, hold = demo_part(demo, since, bot, name)
            signals += new
            state += mine
            extra.append(f"   {name} (din 10.000): {num(total)} € | dacă doar țineai: {num(hold)} €")
    if sol:
        new, mine, total, hold = demo_part(sol, since, turbo, "Turbo")
        signals += new
        state += mine
        extra.append(f"   Turbo (din 10.000): {num(total)} € | dacă doar țineai: {num(hold)} €")
    if demo:
        mine, line = binar_part(demo)
        state += mine
        extra.append(line)
    if forex:
        new, mine, lines = fx_part(forex, since)
        signals += new
        state += mine
        extra += lines
    if not (signals or status):
        return ""
    when = datetime.fromtimestamp(last / 1000, ZoneInfo("Europe/Bucharest"))
    lines = [f"🤖 Roboții tăi, {when:%d.%m, ora %H:%M}", *signals]
    if status:
        lines += ["", "Ce are acum:", *state, "",
                  "Prețuri: " + ", ".join(f"{coin(p)} {price(p, c[-1][4])}" for p, c in data.items()),
                  f"💰 Banii de joacă (fiecare a început cu {num(CAPITAL)}):",
                  *[f"   {n}: {money(n, v)}" for n, v in score.items()], *extra]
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
        body = urllib.parse.urlencode({"chat_id": chat, "text": text}).encode()
        for attempt in range(3):   # un sughiț de rețea nu trebuie să piardă mesajul
            try:
                get(api + "sendMessage", body)
                break
            except OSError:
                if attempt == 2:
                    raise
                time.sleep(5)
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
    demo = {}
    try:   # robotul de 15 minute nu trebuie să oprească mesajele celorlalți
        demo = {p: demo15.candles(get, p) for p in demo15.PAIRS}
        if any(now - (c[-1][0] + demo15.M15) > H4 for c in demo.values()):
            raise ValueError("date vechi")
    except Exception as e:
        demo = {}
        print(f"Robot 15min sărit ({type(e).__name__}).")
    sol = {}
    try:   # Solana nu trebuie să oprească mesajele celorlalți
        sol = {p: demo15.candles(get, p) for p in turbo.PAIRS}
    except Exception as e:
        print(f"Turbo sărit ({type(e).__name__}).")
    forex = {}
    try:   # robotul cu levier nu trebuie să oprească mesajele celorlalți
        old = fx15.archive()
        forex = {p: fx15.candles(get, p, old) for p in FX}
    except Exception as e:
        forex = {}
        print(f"Forex și Levier sărite ({type(e).__name__}).")
    status_ = "--status" in sys.argv
    try:   # fișierul agentului nu trebuie să oprească mesajele roboților
        decisions = json.loads(Path(os.environ.get("AGENT_FILE") or agent.FILE).read_text())
        text = report(data, status_, since, now, decisions, demo, forex, sol)
    except Exception as e:
        print(f"Agent AI sărit ({type(e).__name__}).")
        text = report(data, status_, since, now, demo=demo, forex=forex, sol=sol)
    if text:
        send(text)
    else:
        print("Niciun semnal nou.")


if __name__ == "__main__":
    main()
