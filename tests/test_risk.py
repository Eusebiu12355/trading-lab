import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "user_data" / "strategies"))
import risk  # noqa: E402

NOW = datetime(2025, 5, 10, 12, tzinfo=timezone.utc)
ago = lambda days, hours=0: NOW - timedelta(days=days, hours=hours)


class TestRisk(unittest.TestCase):
    def test_stop_is_clamped(self):
        self.assertEqual(risk.stop_distance(0.1, 100), 0.01)
        self.assertEqual(risk.stop_distance(1.0, 100), 0.02)
        self.assertEqual(risk.stop_distance(9.0, 100), 0.03)
        self.assertEqual(risk.stop_distance(float("nan"), 100), 0.03)

    def test_position_size(self):
        self.assertEqual(risk.position_size(1000, 0.01), 250)          # plafon 25%
        self.assertAlmostEqual(risk.position_size(1000, 0.03), 166.67, 2)

    def test_daily_loss(self):
        self.assertEqual(risk.entry_block([(ago(0, 2), -20)], NOW, 1000), "pierdere zilnica")
        self.assertIsNone(risk.entry_block([(ago(0, 2), -19)], NOW, 1000))
        self.assertIsNone(risk.entry_block([(ago(1), -20)], NOW, 1000))

    def test_pause_review_and_stop(self):
        ten = [(ago(3), -100)]
        self.assertEqual(risk.entry_block(ten, NOW, 1000), "pauza 10%")
        self.assertIsNone(risk.entry_block(ten, NOW, 1000, reviewed_at=ago(2)))
        self.assertIsNone(risk.entry_block(ten, NOW, 1000, halts=False))
        fifteen = ten + [(ago(2), -50)]
        self.assertEqual(risk.entry_block(fifteen, NOW, 1000, reviewed_at=ago(1)), "oprire 15%")

    def test_drawdown_from_peak(self):
        self.assertAlmostEqual(risk.drawdown(1000, [200, -120]), 0.10)


if __name__ == "__main__":
    unittest.main()
