import talib.abstract as ta

from lab_base import LabBase


class RevenireRSI(LabBase):
    """Revenire la medie: RSI sub 30 și preț sub banda Bollinger de jos; iese la medie."""

    def signals(self, df):
        bands = ta.BBANDS(df, timeperiod=20, nbdevup=2.0, nbdevdn=2.0)
        entry = (ta.RSI(df, timeperiod=14) < 30) & (df["close"] < bands["lowerband"])
        return entry, df["close"] > bands["middleband"]
