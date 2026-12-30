"""Robotul de opțiuni binare, numai pe joacă: benzi Bollinger (20, 2) pe 15m, contra mișcării.

Prețul închide peste banda de sus = pariază că lumânarea următoare coboară; sub banda de jos = urcă.
10.000 € de joacă, 100 € pe pariu, câștig 80%.
Câștigă doar dacă prețul merge peste 0,02% în direcția aleasă (preț mai prost la broker). Binarele sunt interzise în UE pentru retail.
"""
import demo15

CAPITAL, STAKE, PAYOUT, SPREAD = 10_000.0, 100.0, 0.8, 0.0002
START = 1798653600000  # ms UTC, momentul pornirii


def signal(closes):
    """+1 urcă, -1 coboară, 0 fără pariu (ultimele 20 de închideri)."""
    w = closes[-20:]
    mean = sum(w) / 20
    sd = (sum((x - mean) ** 2 for x in w) / 20) ** 0.5
    return -1 if w[-1] > mean + 2 * sd else 1 if w[-1] < mean - 2 * sd else 0


def replay(c, start=START):
    """(rezultat în euro, pariuri [(ora, direcție, preț, câștigat)], pariul în curs sau 0)."""
    profit, bets, pending = 0.0, [], 0
    closes = [x[4] for x in c]
    for i in range(19, len(c)):
        if c[i][0] + demo15.M15 <= start:
            continue
        side = signal(closes[i - 19:i + 1])
        if not side:
            continue
        if i + 1 == len(c):
            pending = side
            break
        won = (closes[i + 1] / closes[i] - 1) * side > SPREAD
        profit += STAKE * PAYOUT if won else -STAKE
        bets.append((c[i + 1][0] + demo15.M15, side, closes[i], won))
    return profit, bets, pending
