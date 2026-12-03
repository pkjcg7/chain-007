import unittest

from index_alerts.logic import breakout_direction


class BreakoutDirectionTests(unittest.TestCase):
    def test_only_prices_strictly_outside_previous_day_range_trigger(self) -> None:
        self.assertEqual(
            breakout_direction(price=101.01, previous_high=101, previous_low=99),
            "up",
        )
        self.assertEqual(
            breakout_direction(price=98.99, previous_high=101, previous_low=99),
            "down",
        )
        self.assertIsNone(
            breakout_direction(price=101, previous_high=101, previous_low=99)
        )
        self.assertIsNone(
            breakout_direction(price=99, previous_high=101, previous_low=99)
        )

    def test_buffer_is_percentage_of_each_breakout_level(self) -> None:
        self.assertIsNone(
            breakout_direction(
                price=100.04,
                previous_high=100,
                previous_low=90,
                buffer_pct=0.05,
            )
        )
        self.assertEqual(
            breakout_direction(
                price=100.06,
                previous_high=100,
                previous_low=90,
                buffer_pct=0.05,
            ),
            "up",
        )

    def test_invalid_ranges_and_buffers_are_rejected(self) -> None:
        with self.assertRaises(ValueError):
            breakout_direction(price=10, previous_high=9, previous_low=11)
        with self.assertRaises(ValueError):
            breakout_direction(price=10, previous_high=11, previous_low=9, buffer_pct=-1)
