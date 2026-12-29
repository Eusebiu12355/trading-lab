"""Al cincilea jucător: agentul AI (Claude), până la 3 decizii pe zi (din 2026-12-30), BTC și ETH în EUR, bani de joacă.

Deciziile stau în agent/decizii.json; ora și prețul se pun automat, deci nu se pot alege după.
Folosire: python3 lab/agent.py date
          python3 lab/agent.py decide buy|sell|hold "de ce BTC" buy|sell|hold "de ce ETH"
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "user_data" / "strategies"))
import risk  # noqa: E402

FILE = Path(__file__).resolve().parents[1] / "agent" / "decizii.json"
PAIRS = ("BTC-EUR", "ETH-EUR")
H4 = 4 * 3600 * 1000
CAPITAL, FEE = 10_000, 0.0025


def result(entry, price):
    return price * (1 - FEE) / (entry * (1 + FEE)) - 1


def replay(decisions, candles):
    """O monedă. Întoarce (poziția sau None, închiderile (ora, tip, preț, poziție), profit).

    Stopul se verifică pe lumânările 4h care încep după cumpărare.
    """
    pos, closed, profit = None, [], 0.0

    def close(ts, kind, price):
        nonlocal pos, profit
        size = risk.position_size(CAPITAL, 1 - pos["stop"] / pos["price"])
        profit += size * result(pos["price"], price)
        closed.append((ts, kind, price, pos))
        pos = None

    def check_stop(until):
        for ts, o, _, low, _, _ in candles:
            if pos and pos["ts"] <= ts and ts + H4 <= until and low <= pos["stop"]:
                close(ts + H4, "STOP", min(o, pos["stop"]))

    for d in sorted(decisions, key=lambda d: d["ts"]):
        check_stop(d["ts"])
        if d["action"] == "buy" and not pos:
            pos = d
        elif d["action"] == "sell" and pos:
            close(d["ts"], "VINDE", d["price"])
    check_stop(float("inf"))
    return pos, closed, profit


def main():
    import semnale as s

    decisions = json.loads(FILE.read_text())
    data = {p: s.candles(p) for p in PAIRS}
    price = {p: float(s.get(f"https://eea.okx.com/api/v5/market/ticker?instId={p}")["data"][0]["last"])
             for p in PAIRS}
    if sys.argv[1:] == ["date"]:
        total = CAPITAL
        for p, c in data.items():
            pos, closed, profit = replay([d for d in decisions if d["pair"] == p], c)
            total += profit
            close = [x[4] for x in c]
            print(f"\n{p}: {price[p]:.0f} €; 1z {100 * (price[p] / close[-6] - 1):+.1f}%, "
                  f"7z {100 * (price[p] / close[-42] - 1):+.1f}%, 30z {100 * (price[p] / close[-180] - 1):+.1f}%")
            print(f"  4h: EMA20 {s.ema(close, 20)[-1]:.0f}, EMA100 {s.ema(close, 100)[-1]:.0f}, "
                  f"ATR {s.atr(c)[-1]:.0f}; 30z maxim {max(x[2] for x in c[-180:]):.0f}, "
                  f"minim {min(x[3] for x in c[-180:]):.0f}")
            d = s.get(f"https://eea.okx.com/api/v5/market/candles?instId={p}&bar=1Dutc&limit=300")["data"]
            zile = [float(r[4]) for r in reversed(d) if r[8] == "1"]
            ma, ma_veche = sum(zile[-200:]) / 200, sum(zile[-220:-20]) / 200
            print(f"  zilnic: media 200 = {ma:.0f} ({'urcă' if ma > ma_veche else 'coboară'} față de acum 20 de zile), "
                  f"prețul {'peste' if price[p] > ma else 'sub'} ea; schimbare pe 3 luni "
                  f"{100 * (price[p] / zile[-90] - 1):+.1f}%")
            print(f"  4h: maxim 48 bare {max(x[2] for x in c[-48:]):.0f}, minim 24 bare {min(x[3] for x in c[-24:]):.0f}; "
                  "ultimele 12 închideri:", " ".join(f"{x:.0f}" for x in close[-12:]))
            print("  închideri zilnice (14):", " ".join(f"{x:.0f}" for x in close[-79::6]))
            print("  poziția:", f"cumpărat la {pos['price']:.0f}, stop {pos['stop']:.0f}, "
                  f"acum {100 * result(pos['price'], price[p]):+.1f}%" if pos else "nimic")
        print(f"\nBani închiși: {total:.0f} €. Ultimele decizii:")
        for d in decisions[-6:]:
            print(f"  {time.strftime('%d.%m', time.gmtime(d['ts'] / 1000))} {d['pair']} {d['action']}: {d['why']}")
        return
    if len(sys.argv) != 6 or sys.argv[1] != "decide" or {sys.argv[2], sys.argv[4]} - {"buy", "sell", "hold"}:
        sys.exit(__doc__)
    now = int(time.time() * 1000)
    if any(now - d["ts"] < 3 * 3600 * 1000 for d in decisions):
        sys.exit("Ultima decizie are sub 3 ore. Nu se schimbă.")
    for p, action, why in zip(PAIRS, sys.argv[2::2], sys.argv[3::2]):
        pos = replay([d for d in decisions if d["pair"] == p], data[p])[0]
        if (action == "buy" and pos) or (action == "sell" and not pos):
            sys.exit(f"{p}: '{action}' nu se poate acum.")
        d = {"ts": now, "pair": p, "action": action, "price": price[p], "why": why[:300]}
        if action == "buy":
            d["stop"] = price[p] * (1 - risk.stop_distance(s.atr(data[p])[-1], price[p]))
        decisions.append(d)
    FILE.write_text(json.dumps(decisions, ensure_ascii=False, indent=1) + "\n")
    print("Scris.")


if __name__ == "__main__":
    main()
