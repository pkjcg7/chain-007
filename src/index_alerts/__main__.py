from __future__ import annotations

import asyncio
import logging
import os
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

from index_alerts.alerts import AlertSender
from index_alerts.config import Settings
from index_alerts.logic import breakout_direction

IST = ZoneInfo("Asia/Kolkata")
HISTORY_DAYS = 10
logger = logging.getLogger("index_alerts")


@dataclass(frozen=True)
class PreviousDayRange:
    high: float
    low: float
    trading_date: date
    as_of_date: date


def _index_key(name: str) -> str:
    normalized = " ".join(name.upper().split())
    if "NIFTY" in normalized:
        return "NIFTY 50"
    if "SENSEX" in normalized:
        return "SENSEX"
    raise ValueError(f"Received an unrecognized index from the Kotak feed: {name!r}")


async def _previous_day_range(
    client: Any,
    exchange_segment: str,
    instrument_token: str,
    today: date,
) -> PreviousDayRange:
    if not instrument_token.isdigit():
        raise ValueError(
            "Kotak feed did not provide a numeric index token for historical data: "
            f"{instrument_token!r}"
        )

    start = today - timedelta(days=HISTORY_DAYS)
    response = await asyncio.to_thread(
        client.historical_data,
        neosymbol=f"{exchange_segment}|{instrument_token}",
        interval="D",
        from_date=start.isoformat(),
        to_date=today.isoformat(),
    )
    if not isinstance(response, dict) or response.get("status") != "success":
        raise RuntimeError(f"Kotak historical data request failed: {response!r}")

    data = response.get("data")
    candles = data.get("candles") if isinstance(data, dict) else None
    if not isinstance(candles, list):
        raise RuntimeError(f"Kotak historical data has no candle list: {response!r}")

    for candle in reversed(candles):
        if not isinstance(candle, (list, tuple)) or len(candle) < 4:
            continue
        try:
            candle_date = date.fromisoformat(str(candle[0])[:10])
            high, low = float(candle[2]), float(candle[3])
        except (TypeError, ValueError):
            continue
        if candle_date < today:
            if high <= 0 or low <= 0 or high < low:
                raise RuntimeError(f"Invalid previous-day candle returned by Kotak: {candle!r}")
            return PreviousDayRange(
                high=high,
                low=low,
                trading_date=candle_date,
                as_of_date=today,
            )

    raise RuntimeError(
        f"No completed daily candle before {today.isoformat()} for "
        f"{exchange_segment}|{instrument_token}"
    )


async def _collect_feed(
    ws: Any,
    client: Any,
    latest: dict[str, tuple[float, PreviousDayRange]],
) -> None:
    from neo_api_client.websocket.feed import SFeedIndex

    async for message in ws:
        if not isinstance(message, SFeedIndex):
            continue
        index = _index_key(message.name)
        today = datetime.now(IST).date()
        if index not in latest or latest[index][1].as_of_date != today:
            day_range = await _previous_day_range(
                client,
                message.exchange_segment,
                message.instrument_token,
                today,
            )
            latest[index] = (message.last_traded_price, day_range)
            logger.info(
                "%s previous session (%s): high %.2f, low %.2f",
                index,
                day_range.trading_date,
                day_range.high,
                day_range.low,
            )
        else:
            _, day_range = latest[index]
            latest[index] = (message.last_traded_price, day_range)

    raise RuntimeError("Kotak Neo index feed ended unexpectedly")


async def _run(settings: Settings) -> None:
    import pyotp
    from neo_api_client import NeoAPI
    from neo_api_client.websocket.feed import WsToken

    client = NeoAPI(
        consumer_key=settings.neo_consumer_key,
        environment=settings.neo_environment,
    )
    login_response = await asyncio.to_thread(
        client.totp_login,
        mobile_number=settings.neo_mobile_number,
        ucc=settings.neo_ucc,
        totp=pyotp.TOTP(settings.neo_totp_secret).now(),
    )
    if isinstance(login_response, dict) and login_response.get("error"):
        raise RuntimeError(f"Kotak Neo TOTP login failed: {login_response['error']!r}")
    validate_response = await asyncio.to_thread(client.totp_validate, mpin=settings.neo_mpin)
    if isinstance(validate_response, dict) and validate_response.get("error"):
        raise RuntimeError(f"Kotak Neo MPIN validation failed: {validate_response['error']!r}")

    sender = AlertSender(settings)
    latest: dict[str, tuple[float, PreviousDayRange]] = {}
    alerted: set[tuple[date, str, str]] = set()

    async with client.create_websocket() as ws:
        await ws.subscribe_index(
            [
                WsToken("nse_cm", "Nifty 50"),
                WsToken("bse_cm", "SENSEX"),
            ]
        )
        feed_task = asyncio.create_task(_collect_feed(ws, client, latest))
        try:
            while True:
                await asyncio.sleep(settings.check_interval_seconds)
                if feed_task.done():
                    await feed_task
                now = datetime.now(IST)
                market_time = now.time().replace(tzinfo=None)
                if now.weekday() >= 5 or not time(9, 15) <= market_time <= time(15, 30):
                    continue
                today = now.date()
                for index, (price, day_range) in tuple(latest.items()):
                    direction = breakout_direction(
                        price=price,
                        previous_high=day_range.high,
                        previous_low=day_range.low,
                        buffer_pct=settings.breakout_buffer_pct,
                    )
                    alert_key = (today, index, direction) if direction else None
                    if direction is None or alert_key in alerted:
                        continue

                    message = (
                        f"{index} {direction.upper()} breakout\n"
                        f"Price: {price:,.2f}\n"
                        f"Previous session ({day_range.trading_date}): "
                        f"high {day_range.high:,.2f}, low {day_range.low:,.2f}\n"
                        f"Checked: {datetime.now(IST):%Y-%m-%d %H:%M:%S} IST"
                    )
                    await sender.send(message)
                    alerted.add(alert_key)
                    logger.info("Sent %s %s breakout alert at %.2f", index, direction, price)
        finally:
            feed_task.cancel()
            try:
                await feed_task
            except asyncio.CancelledError:
                pass


def main() -> None:
    load_dotenv()
    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO").upper(),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    settings = Settings.from_env()
    try:
        asyncio.run(_run(settings))
    except KeyboardInterrupt:
        logger.info("Stopped by user")


if __name__ == "__main__":
    main()
