from __future__ import annotations

import asyncio
import json
import urllib.error
import urllib.request

from index_alerts.config import Settings


class AlertSender:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    async def send(self, message: str) -> None:
        await asyncio.gather(
            asyncio.to_thread(self._send_telegram, message),
            asyncio.to_thread(self._send_slack, message),
        )

    def _send_telegram(self, message: str) -> None:
        endpoint = (
            "https://api.telegram.org/bot"
            f"{self._settings.telegram_bot_token}/sendMessage"
        )
        self._post_json(
            endpoint,
            {"chat_id": self._settings.telegram_chat_id, "text": message},
            expect_json=True,
        )

    def _send_slack(self, message: str) -> None:
        self._post_json(
            self._settings.slack_webhook_url,
            {"text": message},
            expect_json=False,
        )

    @staticmethod
    def _post_json(url: str, payload: dict[str, str], *, expect_json: bool) -> None:
        request = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=15) as response:
                body = response.read().decode("utf-8")
        except urllib.error.URLError as exc:
            raise RuntimeError(f"Alert delivery failed: {exc}") from exc

        if expect_json:
            try:
                result = json.loads(body)
            except json.JSONDecodeError as exc:
                raise RuntimeError("Telegram returned an invalid response") from exc
            if not isinstance(result, dict) or not result.get("ok"):
                raise RuntimeError(f"Telegram rejected the alert: {result!r}")
        elif body.strip().lower() != "ok":
            raise RuntimeError(f"Slack rejected the alert: {body!r}")
