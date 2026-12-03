# NIFTY / SENSEX breakout alerts

A Python service that uses the official [Kotak Neo Python SDK](https://github.com/Kotak-Neo/kotak-neo-python) to watch the NIFTY 50 and SENSEX live index feeds. On weekdays from 9:15 to 15:30 IST, it checks every minute for a move beyond the previous trading session's high or low and sends one alert per index and direction to Telegram and Slack.

See [Pilot.md](Pilot.md) for the pilot behavior and limitations.

## Setup

Requires Python 3.10 or newer and a Kotak Neo Trade API application with TOTP enabled.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
cp .env.example .env
```

Fill in `.env` with:

- Kotak Neo consumer key, registered mobile number, UCC, MPIN, and TOTP secret.
- Telegram bot token and chat ID.
- A Slack incoming webhook URL.

The TOTP secret and broker credentials grant access to your account. Keep `.env` private; it is ignored by git. Create a Telegram bot with BotFather and start a chat with it before using the chat ID. Create an incoming webhook in the Slack workspace where alerts should be delivered.

## Run

```bash
python -m index_alerts
```

The service uses the Kotak Neo SFeed index WebSocket and the SDK's daily historical candles. It logs in with TOTP and MPIN, then subscribes to `Nifty 50` on `nse_cm` and `SENSEX` on `bse_cm`.

## Configuration

All settings are environment variables; see `.env.example`.

- `CHECK_INTERVAL_SECONDS` (default `60`): breakout evaluation interval.
- `BREAKOUT_BUFFER_PCT` (default `0`): additional percentage beyond the previous high/low required to trigger.
- `NEO_ENVIRONMENT` (default `prod`): Kotak Neo API environment.

The alert is based on the broker's previous daily candle, not an intraday opening range. Each direction is alerted once per index per local trading day. This is an alerting tool only; it does not place orders or recommend trades.

## Test

```bash
python -m unittest discover -s tests
```
