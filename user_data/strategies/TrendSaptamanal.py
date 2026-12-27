from datetime import datetime

from pandas import DataFrame

from lab_base import LabBase

WEEKS = 20
SHARE = 0.20   # din capital pe monedă


class TrendSaptamanal(LabBase):
    """Trend lent: duminică seara compară închiderea săptămânii cu media ultimelor 20; execută luni.

    Limite de risc proprii (acceptate doar pentru test): 20% pe monedă, stop de urgență 20%.
    """

    timeframe = "1d"
    stoploss = -0.20
    use_custom_stoploss = False
    startup_candle_count = 150

    def signals(self, df: DataFrame) -> tuple:
        sunday = df["date"].dt.dayofweek == 6
        week = df.loc[sunday, "close"]
        mean = week.rolling(WEEKS).mean()
        entry = (week > mean).reindex(df.index, fill_value=False)
        exit_ = (week <= mean).reindex(df.index, fill_value=False)
        return entry, exit_

    def custom_stake_amount(self, pair: str, current_time: datetime, current_rate: float,
                            proposed_stake: float, min_stake: float | None, max_stake: float,
                            leverage: float, entry_tag: str | None, side: str, **kwargs) -> float:
        return min(SHARE * self.wallets.get_total_stake_amount(), max_stake)
