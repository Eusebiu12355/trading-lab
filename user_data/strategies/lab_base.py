"""Baza comună: filtrul "stai" și limitele de risc. Strategiile adaugă doar semnalele."""

from datetime import datetime, timezone

import talib.abstract as ta
from pandas import DataFrame

from freqtrade.persistence import Trade
from freqtrade.strategy import IStrategy, informative, stoploss_from_absolute

import risk


class LabBase(IStrategy):
    INTERFACE_VERSION = 3
    timeframe = "15m"
    can_short = False
    minimal_roi = {"0": 100}          # ieșirea vine din semnal sau din stop
    stoploss = -risk.MAX_STOP
    use_custom_stoploss = True
    process_only_new_candles = True
    startup_candle_count = 400

    @informative("1d")
    def populate_indicators_1d(self, df: DataFrame, metadata: dict) -> DataFrame:
        df["sma200"] = ta.SMA(df, timeperiod=200)   # doar zile deja închise
        return df

    def signals(self, df: DataFrame) -> tuple:
        """Returnează (condiție de intrare, condiție de ieșire)."""
        raise NotImplementedError

    def populate_indicators(self, df: DataFrame, metadata: dict) -> DataFrame:
        df["atr"] = ta.ATR(df, timeperiod=14)
        return df

    def populate_entry_trend(self, df: DataFrame, metadata: dict) -> DataFrame:
        entry, _ = self.signals(df)
        entry = entry & (df["volume"] > 0)      # "stai" pe lumânări fără tranzacții
        if self.config.get("lab_trend_filter", False):
            entry = entry & (df["close_1d"] > df["sma200_1d"])   # "stai" când trendul mare nu urcă
        df.loc[entry, "enter_long"] = 1
        return df

    def populate_exit_trend(self, df: DataFrame, metadata: dict) -> DataFrame:
        _, exit_ = self.signals(df)
        df.loc[exit_, "exit_long"] = 1
        return df

    def _stop_now(self, pair: str) -> float:
        df, _ = self.dp.get_analyzed_dataframe(pair, self.timeframe)
        last = df.iloc[-1]
        return risk.stop_distance(last["atr"], last["close"])

    def custom_stake_amount(self, pair: str, current_time: datetime, current_rate: float,
                            proposed_stake: float, min_stake: float | None, max_stake: float,
                            leverage: float, entry_tag: str | None, side: str, **kwargs) -> float:
        equity = self.wallets.get_total_stake_amount()
        return min(risk.position_size(equity, self._stop_now(pair)), max_stake)

    def order_filled(self, pair: str, trade: Trade, order, current_time: datetime, **kwargs) -> None:
        if order.ft_order_side == trade.entry_side and trade.get_custom_data("stop") is None:
            trade.set_custom_data("stop", self._stop_now(pair))

    def custom_stoploss(self, pair: str, trade: Trade, current_time: datetime, current_rate: float,
                        current_profit: float, after_fill: bool, **kwargs) -> float | None:
        dist = trade.get_custom_data("stop") or risk.MAX_STOP
        return stoploss_from_absolute(trade.open_rate * (1 - dist), current_rate)

    def confirm_trade_entry(self, pair: str, order_type: str, amount: float, rate: float,
                            time_in_force: str, current_time: datetime, entry_tag: str | None,
                            side: str, **kwargs) -> bool:
        closed = [(t.close_date_utc, t.close_profit_abs or 0.0)
                  for t in Trade.get_trades_proxy(is_open=False)]
        reviewed = self.config.get("lab_reviewed_at")
        if reviewed:
            reviewed = datetime.fromisoformat(reviewed).replace(tzinfo=timezone.utc)
        reason = risk.entry_block(closed, current_time, self.config["dry_run_wallet"],
                                  self.config.get("lab_halts", True), reviewed)
        return reason is None
