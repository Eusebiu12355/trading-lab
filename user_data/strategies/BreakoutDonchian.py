from lab_base import LabBase


class BreakoutDonchian(LabBase):
    """Breakout: cumpără peste maximul ultimelor 48 de lumânări, vinde sub minimul ultimelor 24."""

    def signals(self, df):
        high = df["high"].rolling(48).max().shift(1)
        low = df["low"].rolling(24).min().shift(1)
        return df["close"] > high, df["close"] < low
