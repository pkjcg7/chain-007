# Supertrend index alerts

A Python service that uses the official [Kotak Neo Python SDK](https://github.com/Kotak-Neo/kotak-neo-python) to watch the NIFTY 50 and SENSEX live index feeds. On weekdays from 9:15 to 15:30 IST, it builds one-minute candles and sends Supertrend direction-change alerts to Telegram and Slack.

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

The service uses the Kotak Neo SFeed index WebSocket. It logs in with TOTP and MPIN, then subscribes to `Nifty 50` on `nse_cm` and `SENSEX` on `bse_cm`.

While it is running, open `http://127.0.0.1:8080` to view recent alerts. The dashboard is local to the machine and keeps the latest 500 alerts in memory for the current run.

## Configuration

All settings are environment variables; see `.env.example`.

- `NEO_ENVIRONMENT` (default `prod`): Kotak Neo API environment.
- `SUPERTREND_PERIOD` (default `10`): ATR period for Supertrend.
- `SUPERTREND_MULTIPLIER` (default `3`): ATR multiplier for Supertrend.
- `DASHBOARD_PORT` (default `8080`): local dashboard port. The dashboard binds to `127.0.0.1`.

Supertrend signals use completed one-minute candles aggregated from live feed prices. The indicator warms up from live candles after startup and sends an alert when its direction flips; no alert is sent for its initial direction. This is an alerting tool only; it does not place orders or recommend trades.

## Test

```bash
python -m unittest discover -s tests
```
