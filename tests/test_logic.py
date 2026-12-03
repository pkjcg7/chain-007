import unittest
from datetime import datetime, timedelta, timezone

from index_alerts.logic import MinuteCandleBuilder, Supertrend


class SupertrendTests(unittest.TestCase):
    def test_waits_for_atr_period_then_reports_direction_flips(self) -> None:
        indicator = Supertrend(period=1, multiplier=1)
        first = indicator.update(high=101, low=99, close=100.5)
        self.assertEqual(first.direction, "up")
        self.assertFalse(first.flipped)

        down = indicator.update(high=97, low=95, close=95.5)
        self.assertEqual(down.direction, "down")
        self.assertTrue(down.flipped)

        up = indicator.update(high=105, low=103, close=104)
        self.assertEqual(up.direction, "up")
        self.assertTrue(up.flipped)

    def test_waits_until_enough_candles_are_available(self) -> None:
        indicator = Supertrend(period=2)
        self.assertIsNone(indicator.update(high=11, low=9, close=10))
        self.assertIsNotNone(indicator.update(high=12, low=10, close=11))

    def test_rejects_invalid_settings_and_candles(self) -> None:
        with self.assertRaises(ValueError):
            Supertrend(period=0)
        with self.assertRaises(ValueError):
            Supertrend(multiplier=0)
        with self.assertRaises(ValueError):
            Supertrend().update(high=9, low=10, close=9.5)


class MinuteCandleBuilderTests(unittest.TestCase):
    def test_aggregates_ticks_and_closes_candle_on_next_minute(self) -> None:
        builder = MinuteCandleBuilder()
        start = datetime(2026, 12, 3, 9, 15, tzinfo=timezone.utc)
        self.assertIsNone(builder.update(start, 100))
        self.assertIsNone(builder.update(start + timedelta(seconds=30), 102))

        closed = builder.update(start + timedelta(minutes=1), 101)
        self.assertEqual((closed.high, closed.low, closed.close), (102, 100, 102))
        self.assertEqual(closed.timestamp, start)

    def test_rejects_nonpositive_price(self) -> None:
        with self.assertRaises(ValueError):
            MinuteCandleBuilder().update(datetime.now(), 0)
