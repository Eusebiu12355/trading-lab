import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lab"))
import semnale as s  # noqa: E402


def series(last_close, n=600):
    """Preț plat la 100 (maxim 101, minim 99), cu ultima lumânare aleasă."""
    c = [(s.START + i * s.H4, 100.0, 101.0, 99.0, 100.0, 1.0) for i in range(n)]
    c[-1] = (c[-1][0], 100.0, max(101.0, last_close), 99.0, last_close, 1.0)
    return c


class TestSemnale(unittest.TestCase):
    def test_buy_message_has_size_and_stop(self):
        text = s.report({"BTC-EUR": series(110.0)}, False)
        self.assertIn("A CUMPĂRAT BTC", text)
        self.assertIn("stop", text)

    def test_missed_signal_is_recovered_once(self):
        c = series(110.0)
        closed = c[-1][0] + s.H4
        c.append((closed, 110.0, 111.0, 109.0, 110.0, 1.0))
        data, now = {"BTC-EUR": c}, closed + s.H4
        self.assertIn("A CUMPĂRAT", s.report(data, False, since=closed - s.H4, now=now))
        self.assertNotIn("A CUMPĂRAT", s.report(data, False, since=closed + 60_000, now=now))

    def test_stop_and_score(self):
        c = series(110.0)
        c.append((c[-1][0] + s.H4, 110.0, 110.0, 90.0, 95.0, 1.0))
        text = s.report({"BTC-EUR": c}, True)
        self.assertIn("LA STOP BTC", text)
        score = next(l for l in text.splitlines() if l.strip().startswith("Trend: "))
        self.assertNotIn(": 10.000 €", score)
        self.assertIn("Elan: ", text)

    def test_agent_buy_then_stop(self):
        c = series(100.0)
        d = {"ts": c[-3][0], "pair": "BTC-EUR", "action": "buy", "price": 100.0, "stop": 97.0, "why": "test"}
        c[-1] = (c[-1][0], 100.0, 100.0, 90.0, 95.0, 1.0)
        pos, closed, profit = s.agent.replay([d], c)
        self.assertIsNone(pos)
        self.assertEqual(closed[0][1:3], ("STOP", 97.0))
        self.assertLess(profit, 0)
        text = s.report({"BTC-EUR": c}, True, since=d["ts"] - s.H4, decisions=[d])
        self.assertIn("Agentul AI", text)
        self.assertIn("Agent AI: ", text)

    def test_demo15_buys_then_sells_without_stop(self):
        d = s.demo15
        c = [(d.START + (i - 48) * d.M15, 100.0, 101.0, 99.0, 100.0) for i in range(48)]
        c.append((d.START, 100.0, 102.0, 100.0, 102.0))
        c.append((d.START + d.M15, 102.0, 102.0, 90.0, 90.0))
        money, qty, _, ops = d.replay(c, d.START)
        self.assertEqual([o[1] for o in ops], ["CUMPĂRĂ", "VINDE"])
        self.assertLess(money, d.CAPITAL)
        self.assertEqual(qty, 0)

    def test_rapid_buys_the_drop_and_sells_the_bounce(self):
        r, d = s.rapid, s.demo15
        closes = [100.0] * 48 + [99.0, 98.5, 98.0, 101.0]
        c = [(r.START + (i - 48) * d.M15, x, x, x, x) for i, x in enumerate(closes)]
        ops = r.replay(c, r.START)[3]
        self.assertEqual([o[1] for o in ops], ["CUMPĂRĂ", "VINDE"])

    def test_binary_bet_and_leverage_multiply(self):
        b, d = s.binar, s.demo15
        closes = [100.0] * 25 + [110.0, 105.0]
        c = [(b.START + (i - 24) * d.M15, x, x, x, x) for i, x in enumerate(closes)]
        profit, bets, _ = b.replay(c, b.START)
        self.assertEqual((bets[0][1], bets[0][3], profit), (-1, True, 16.0))
        lv = s.levier
        days = [(lv.START + (i - 20) * lv.DAY, *[1.0 - i * 0.001] * 4) for i in range(20)]
        money, side, entry, _ = lv.replay(days, days[-1][4] * 1.01)
        self.assertEqual(side, 1)
        self.assertTrue(5400 < money < 5600)   # +1% x levier 10

    def test_elan_buys_big_candle_with_atr_stop(self):
        pos, events = s.replay(series(110.0), s.elan)
        self.assertEqual(events[-1][1], "CUMPĂRĂ")
        self.assertTrue(100 < pos[1] < 108)          # 1,5 x ATR sub prețul de cumpărare

    def test_forex_robot_is_separate_and_in_dollars(self):
        c = [(t, o / 100, h / 100, l / 100, x / 100, v) for t, o, h, l, x, v in series(110.0)]
        text = s.report({"EURUSD": c}, True)
        self.assertIn("Forex A CUMPĂRAT EUR/USD la 1.1000 $", text)
        self.assertNotIn("Elan", text)

    def test_quiet_means_no_message(self):
        c = series(100.0)
        last = c[-1][0] + s.H4
        self.assertEqual(s.report({"BTC-EUR": c}, False, since=last - 60_000, now=last + 60_000), "")


if __name__ == "__main__":
    unittest.main()
