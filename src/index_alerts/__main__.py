from __future__ import annotations

import asyncio
import logging
import os
from datetime import date, datetime, time
from typing import Any
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

from index_alerts.alerts import AlertSender
from index_alerts.config import Settings
from index_alerts.dashboard import AlertDashboard
from index_alerts.logic import MinuteCandleBuilder, Supertrend

IST = ZoneInfo("Asia/Kolkata")
logger = logging.getLogger("index_alerts")


def _index_key(name: str) -> str:
    normalized = " ".join(name.upper().split())
    if "NIFTY" in normalized:
        return "NIFTY 50"
    if "SENSEX" in normalized:
        return "SENSEX"
    raise ValueError(f"Received an unrecognized index from the Kotak feed: {name!r}")


async def _collect_feed(
    ws: Any,
    settings: Settings,
    sender: AlertSender,
    dashboard: AlertDashboard,
) -> None:
    from neo_api_client.websocket.feed import SFeedIndex

    candle_builders: dict[str, MinuteCandleBuilder] = {}
    indicators: dict[str, Supertrend] = {}
    active_date: date | None = None

    async for message in ws:
        if not isinstance(message, SFeedIndex):
            continue
        index = _index_key(message.name)
        now = datetime.now(IST)
        today = now.date()
        if active_date != today:
            candle_builders.clear()
            indicators.clear()
            active_date = today

        market_time = now.time().replace(tzinfo=None)
        if today.weekday() >= 5 or not time(9, 15) <= market_time <= time(15, 30):
            continue

        builder = candle_builders.get(index)
        if builder is None:
            builder = candle_builders[index] = MinuteCandleBuilder()
        candle = builder.update(now, message.last_traded_price)
        if candle is None:
            continue

        indicator = indicators.get(index)
        if indicator is None:
            indicator = indicators[index] = Supertrend(
                period=settings.supertrend_period,
                multiplier=settings.supertrend_multiplier,
            )
        point = indicator.update(high=candle.high, low=candle.low, close=candle.close)
        if point is None or not point.flipped:
            continue

        message_text = (
            f"{index} Supertrend flipped {point.direction.upper()} "
            f"(1m, ATR {settings.supertrend_period} x "
            f"{settings.supertrend_multiplier:g})\n"
            f"Close: {candle.close:,.2f}\n"
            f"Supertrend: {point.value:,.2f}\n"
            f"Candle: {candle.timestamp:%Y-%m-%d %H:%M} IST"
        )
        await sender.send(message_text)
        dashboard.record(
            strategy="Supertrend",
            symbol=index,
            direction=point.direction,
            price=candle.close,
            timestamp=candle.timestamp,
        )
        logger.info(
            "Sent %s Supertrend %s alert at %.2f",
            index,
            point.direction,
            candle.close,
        )

    raise RuntimeError("Kotak Neo index feed ended unexpectedly")


async def _run(settings: Settings, dashboard: AlertDashboard) -> None:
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
    async with client.create_websocket() as ws:
        await ws.subscribe_index(
            [
                WsToken("nse_cm", "Nifty 50"),
                WsToken("bse_cm", "SENSEX"),
            ]
        )
        await _collect_feed(ws, settings, sender, dashboard)


def main() -> None:
    load_dotenv()
    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO").upper(),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    settings = Settings.from_env()
    dashboard = AlertDashboard(port=settings.dashboard_port)
    dashboard.start()
    try:
        asyncio.run(_run(settings, dashboard))
    except KeyboardInterrupt:
        logger.info("Stopped by user")
    finally:
        dashboard.close()


if __name__ == "__main__":
    main()
