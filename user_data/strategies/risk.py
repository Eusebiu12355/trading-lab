"""Regulile de risc, ca funcții simple, fără Freqtrade, ca să poată fi testate."""

from datetime import datetime

RISK_PER_TRADE = 0.005   # 0,5% din capital
MAX_POSITION = 0.25      # maximum 25% din capital într-o poziție
MIN_STOP, MAX_STOP = 0.01, 0.03
ATR_MULT = 2.0
DAILY_LOSS = 0.02        # fără intrări noi până a doua zi
PAUSE_DD = 0.10          # pauză până la revizie
STOP_DD = 0.15           # oprire definitivă


def stop_distance(atr: float, price: float) -> float:
    """Distanța stop-loss-ului: 2 x volatilitatea, între 1% și 3%."""
    if not (atr > 0 and price > 0):  # prinde și NaN
        return MAX_STOP
    return min(MAX_STOP, max(MIN_STOP, ATR_MULT * atr / price))


def position_size(equity: float, stop: float) -> float:
    return min(RISK_PER_TRADE * equity / stop, MAX_POSITION * equity)


def drawdown(start: float, profits: list[float]) -> float:
    """Scăderea curentă față de maximul capitalului (din tranzacții închise)."""
    equity = peak = start
    for p in profits:
        equity += p
        peak = max(peak, equity)
    return round(1 - equity / peak, 9)  # altfel exact 10% apare ca 9,999...%


def entry_block(closed: list[tuple[datetime, float]], now: datetime, start: float,
                halts: bool = True, reviewed_at: datetime | None = None) -> str | None:
    """Motivul pentru care nu se intră acum, sau None. `closed` = (data închiderii, profit)."""
    closed = sorted(closed)
    equity_today = start + sum(p for d, p in closed if d.date() < now.date())
    if sum(p for d, p in closed if d.date() == now.date()) <= -DAILY_LOSS * equity_today:
        return "pierdere zilnica"
    if not halts:
        return None
    if drawdown(start, [p for _, p in closed]) >= STOP_DD:
        return "oprire 15%"
    base = start + sum(p for d, p in closed if reviewed_at and d <= reviewed_at)
    if drawdown(base, [p for d, p in closed if not reviewed_at or d > reviewed_at]) >= PAUSE_DD:
        return "pauza 10%"
    return None
