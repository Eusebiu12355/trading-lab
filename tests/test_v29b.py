import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lab"))
import v29b as R  # noqa: E402


def bars(path):
    """24 de ore cu prețurile de deschidere/închidere date de path(h)."""
    return {h: (path(h), max(path(h), path(h + 1)), min(path(h), path(h + 1)), path(h + 1)) for h in range(24)}


def acc():
    return {"sold": 1000.0, "pret": 0.0, "fin": 0.0, "taxe": 0.0, "poz": {}, "ult": {}}


class TestSettle(unittest.TestCase):
    def test_order_uses_price_after_decision_and_pays_fee(self):
        a = acc()          # sare de la 100 la 200 înainte de ora 12, apoi stă: câștig zero, doar taxa
        R.settle(a, 1.0, 1.0, {"BTCUSDT": bars(lambda h: 100 if h < 10 else 200)}, {}, {"BTCUSDT": 0.5}, 12)
        self.assertAlmostEqual(a["pret"], 0)
        self.assertAlmostEqual(a["sold"], 1000 - 500 * 0.0007)

    def test_short_gains_when_price_falls_and_receives_funding(self):
        a = acc()
        R.settle(a, 1.0, 1.0, {"BTCUSDT": bars(lambda h: 100 if h <= 20 else 90)}, {"BTCUSDT": {16: 0.001}}, {"BTCUSDT": -0.5}, 12)
        self.assertAlmostEqual(a["pret"], 50)
        self.assertAlmostEqual(a["fin"], 0.5)
        self.assertAlmostEqual(1000 + a["pret"] + a["fin"] + a["taxe"], a["sold"])

    def test_leverage_multiplies_and_can_liquidate(self):
        one, two = acc(), acc()
        b = {"BTCUSDT": bars(lambda h: 100 + h)}
        R.settle(one, 1.0, 1.0, b, {}, {"BTCUSDT": 0.5}, 0)
        R.settle(two, 1.5, 1.0, b, {}, {"BTCUSDT": 0.5}, 0)
        self.assertAlmostEqual(two["pret"], 1.5 * one["pret"])
        dead = acc()
        R.settle(dead, 1.5, 1.0, {"BTCUSDT": bars(lambda h: 100 if h <= 5 else 200)}, {}, {"BTCUSDT": -1.0}, 0)
        self.assertEqual((dead["sold"], dead["poz"]), (0.0, {}))

    def test_position_is_kept_to_the_next_day(self):
        a = acc()
        R.settle(a, 1.0, 1.0, {"BTCUSDT": bars(lambda h: 100)}, {}, {"BTCUSDT": 0.5}, 12)
        R.settle(a, 1.0, 1.0, {"BTCUSDT": bars(lambda h: 110)}, {})       # deschide cu 10% mai sus
        self.assertAlmostEqual(a["pret"], 50)


if __name__ == "__main__":
    unittest.main()
