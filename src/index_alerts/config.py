from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    neo_consumer_key: str
    neo_mobile_number: str
    neo_ucc: str
    neo_mpin: str
    neo_totp_secret: str
    telegram_bot_token: str
    telegram_chat_id: str
    slack_webhook_url: str
    neo_environment: str = "prod"
    check_interval_seconds: int = 60
    breakout_buffer_pct: float = 0.0

    @classmethod
    def from_env(cls) -> Settings:
        required = (
            "NEO_CONSUMER_KEY",
            "NEO_MOBILE_NUMBER",
            "NEO_UCC",
            "NEO_MPIN",
            "NEO_TOTP_SECRET",
            "TELEGRAM_BOT_TOKEN",
            "TELEGRAM_CHAT_ID",
            "SLACK_WEBHOOK_URL",
        )
        missing = [name for name in required if not os.getenv(name, "").strip()]
        if missing:
            raise ValueError(f"Missing required environment variables: {', '.join(missing)}")

        try:
            interval = int(os.getenv("CHECK_INTERVAL_SECONDS", "60"))
            buffer_pct = float(os.getenv("BREAKOUT_BUFFER_PCT", "0"))
        except ValueError as exc:
            raise ValueError(
                "CHECK_INTERVAL_SECONDS must be an integer and "
                "BREAKOUT_BUFFER_PCT must be a number"
            ) from exc
        if interval < 1:
            raise ValueError("CHECK_INTERVAL_SECONDS must be at least 1")
        if buffer_pct < 0:
            raise ValueError("BREAKOUT_BUFFER_PCT cannot be negative")

        return cls(
            neo_consumer_key=os.environ["NEO_CONSUMER_KEY"].strip(),
            neo_mobile_number=os.environ["NEO_MOBILE_NUMBER"].strip(),
            neo_ucc=os.environ["NEO_UCC"].strip(),
            neo_mpin=os.environ["NEO_MPIN"].strip(),
            neo_totp_secret=os.environ["NEO_TOTP_SECRET"].strip(),
            telegram_bot_token=os.environ["TELEGRAM_BOT_TOKEN"].strip(),
            telegram_chat_id=os.environ["TELEGRAM_CHAT_ID"].strip(),
            slack_webhook_url=os.environ["SLACK_WEBHOOK_URL"].strip(),
            neo_environment=os.getenv("NEO_ENVIRONMENT", "prod").strip() or "prod",
            check_interval_seconds=interval,
            breakout_buffer_pct=buffer_pct,
        )
