from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from math import isfinite


@dataclass(frozen=True)
class SupertrendPoint:
    direction: str
    value: float
    flipped: bool


class Supertrend:
    def __init__(self, *, period: int = 10, multiplier: float = 3.0) -> None:
        if period < 1:
            raise ValueError("period must be at least 1")
        if not isfinite(multiplier) or multiplier <= 0:
            raise ValueError("multiplier must be greater than 0")
        self.period = period
        self.multiplier = multiplier
        self._true_ranges: list[float] = []
        self._atr: float | None = None
        self._previous_close: float | None = None
        self._upper_band: float | None = None
        self._lower_band: float | None = None
        self._direction: str | None = None

    def update(self, *, high: float, low: float, close: float) -> SupertrendPoint | None:
        if (
            not all(isfinite(price) for price in (high, low, close))
            or low <= 0
            or high < low
            or not low <= close <= high
        ):
            raise ValueError("candle prices must be positive and ordered")

        true_range = high - low
        if self._previous_close is not None:
            true_range = max(
                true_range,
                abs(high - self._previous_close),
                abs(low - self._previous_close),
            )

        if self._atr is None:
            self._true_ranges.append(true_range)
            if len(self._true_ranges) < self.period:
                self._previous_close = close
                return None
            self._atr = sum(self._true_ranges) / self.period
        else:
            self._atr = (
                self._atr * (self.period - 1) + true_range
            ) / self.period

        midpoint = (high + low) / 2
        basic_upper = midpoint + self.multiplier * self._atr
        basic_lower = midpoint - self.multiplier * self._atr
        if self._upper_band is None or self._lower_band is None:
            upper_band, lower_band = basic_upper, basic_lower
        else:
            upper_band = (
                basic_upper
                if basic_upper < self._upper_band
                or (self._previous_close is not None and self._previous_close > self._upper_band)
                else self._upper_band
            )
            lower_band = (
                basic_lower
                if basic_lower > self._lower_band
                or (self._previous_close is not None and self._previous_close < self._lower_band)
                else self._lower_band
            )

        previous_direction = self._direction
        if previous_direction is None:
            direction = "up" if close >= midpoint else "down"
        elif previous_direction == "up" and close < lower_band:
            direction = "down"
        elif previous_direction == "down" and close > upper_band:
            direction = "up"
        else:
            direction = previous_direction

        self._upper_band = upper_band
        self._lower_band = lower_band
        self._direction = direction
        self._previous_close = close
        return SupertrendPoint(
            direction=direction,
            value=lower_band if direction == "up" else upper_band,
            flipped=previous_direction is not None and direction != previous_direction,
        )


@dataclass(frozen=True)
class MinuteCandle:
    timestamp: datetime
    high: float
    low: float
    close: float


class MinuteCandleBuilder:
    def __init__(self) -> None:
        self._timestamp: datetime | None = None
        self._high = 0.0
        self._low = 0.0
        self._close = 0.0

    def update(self, timestamp: datetime, price: float) -> MinuteCandle | None:
        if not isfinite(price) or price <= 0:
            raise ValueError("price must be positive")
        minute = timestamp.replace(second=0, microsecond=0)
        if self._timestamp is None:
            self._start(minute, price)
            return None
        if minute == self._timestamp:
            self._high = max(self._high, price)
            self._low = min(self._low, price)
            self._close = price
            return None

        closed = MinuteCandle(self._timestamp, self._high, self._low, self._close)
        self._start(minute, price)
        return closed

    def _start(self, timestamp: datetime, price: float) -> None:
        self._timestamp = timestamp
        self._high = price
        self._low = price
        self._close = price
