from __future__ import annotations

import os
from dataclasses import dataclass
from math import isfinite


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
    supertrend_period: int = 10
    supertrend_multiplier: float = 3.0
    dashboard_port: int = 8080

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
            supertrend_period = int(os.getenv("SUPERTREND_PERIOD", "10"))
            supertrend_multiplier = float(os.getenv("SUPERTREND_MULTIPLIER", "3"))
            dashboard_port = int(os.getenv("DASHBOARD_PORT", "8080"))
        except ValueError as exc:
            raise ValueError(
                "SUPERTREND_PERIOD and DASHBOARD_PORT must be integers; "
                "SUPERTREND_MULTIPLIER must be a number"
            ) from exc
        if supertrend_period < 1:
            raise ValueError("SUPERTREND_PERIOD must be at least 1")
        if not isfinite(supertrend_multiplier) or supertrend_multiplier <= 0:
            raise ValueError("SUPERTREND_MULTIPLIER must be greater than 0")
        if not 1 <= dashboard_port <= 65535:
            raise ValueError("DASHBOARD_PORT must be between 1 and 65535")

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
            supertrend_period=supertrend_period,
            supertrend_multiplier=supertrend_multiplier,
            dashboard_port=dashboard_port,
        )
