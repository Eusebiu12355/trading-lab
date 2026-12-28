from lab_base import LabBase


class FibRevenire(LabBase):
    """Fibonacci: după o urcare, cumpără când prețul a coborât 38-62% din ea și urcă iar."""

    def signals(self, df):
        high, low = df["high"].rolling(48), df["low"].rolling(48)
        top, bottom = high.max().shift(1), low.min().shift(1)
        size = top - bottom
        # urcare = minimul ferestrei a venit înaintea maximului
        top_at = high.apply(lambda w: w.argmax(), raw=True).shift(1)
        bottom_at = low.apply(lambda w: w.argmin(), raw=True).shift(1)
        dip = df["low"].rolling(6).min()
        entry = ((bottom_at < top_at)
                 & (dip <= top - 0.382 * size) & (dip >= top - 0.618 * size)
                 & (df["close"] > df["high"].shift(1)) & (df["close"] < top))
        exit_ = (df["close"] >= top) | (df["close"] < top - 0.786 * size)
        return entry, exit_
