from __future__ import annotations


def breakout_direction(
    *,
    price: float,
    previous_high: float,
    previous_low: float,
    buffer_pct: float = 0.0,
) -> str | None:
    if buffer_pct < 0:
        raise ValueError("buffer_pct cannot be negative")
    if previous_high <= 0 or previous_low <= 0 or previous_high < previous_low:
        raise ValueError("previous-day high and low must be positive and ordered")

    buffer = buffer_pct / 100
    if price > previous_high * (1 + buffer):
        return "up"
    if price < previous_low * (1 - buffer):
        return "down"
    return None
