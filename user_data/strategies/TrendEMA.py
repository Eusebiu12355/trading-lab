import talib.abstract as ta

from lab_base import LabBase


class TrendEMA(LabBase):
    """Trend: cumpără când media de 20 trece peste media de 100, vinde invers."""

    def signals(self, df):
        fast, slow = ta.EMA(df, timeperiod=20), ta.EMA(df, timeperiod=100)
        up = fast > slow
        was_up = up.shift(1, fill_value=False)
        return up & ~was_up & slow.shift(1).notna(), ~up & was_up
