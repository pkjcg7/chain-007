# How the Supertrend alert service works

This project watches the NIFTY 50 and SENSEX live prices from Kotak Neo. It builds one-minute candles, calculates Supertrend, sends an alert when the trend changes direction, and shows sent alerts on a local webpage.

The previous-day high/low breakout feature has been removed. The service does not place trades.

## End-to-end flow

1. Start the service with `python -m index_alerts`.
2. The app reads settings and credentials from environment variables (normally loaded from `.env`).
3. It starts the local dashboard server.
4. It logs in to Kotak Neo using the consumer key, mobile number, UCC, TOTP, and MPIN.
5. It opens a Kotak Neo WebSocket connection and subscribes to NIFTY 50 and SENSEX.
6. During Indian market hours, each incoming live-price message is added to that index's current one-minute candle.
7. When a price message arrives in a later minute, the previous candle is complete. The app passes that candle to the Supertrend calculation.
8. After the indicator has warmed up, a change from uptrend to downtrend or downtrend to uptrend triggers an alert.
9. The alert is sent to Telegram and Slack. After delivery succeeds, it is added to the dashboard's in-memory alert list.
10. The dashboard webpage requests the alert list every five seconds and updates the table.

## When live data is received

Live prices are received as a stream over the Kotak Neo WebSocket; the app does not make a new HTTP price request every minute. After login, the app subscribes once to:

- `Nifty 50` on `nse_cm`
- `SENSEX` on `bse_cm`

Each WebSocket message is handled as it arrives. The time used to group prices into candles is the app's current clock converted to the `Asia/Kolkata` timezone, not a timestamp from the feed message.

The app only builds and evaluates candles Monday to Friday, from 09:15 through 15:30 IST. A candle is finalized when the first price message for a later minute arrives. If messages are missing for a period, the app does not invent candles for the missing minutes. The last candle may remain unprocessed if no later-minute message arrives during the allowed market window.

## How Supertrend alerts are decided

- Candle size: one minute.
- Default ATR period: 10 candles.
- Default ATR multiplier: 3.
- Both values can be changed in `.env`.
- Each index has its own candle builder and Supertrend indicator.
- Indicator state is cleared on a new calendar date and starts warming up again.
- The initial trend direction is not an alert. An alert is sent only on a later direction flip, after enough candles are available to calculate ATR.

The alert includes the index, new direction, ATR settings, candle close, Supertrend value, and candle time.

## What each file does

| File | Purpose |
| --- | --- |
| `src/index_alerts/__main__.py` | Application entry point. Loads `.env`, starts the dashboard, logs in to Kotak Neo, subscribes to the feeds, assembles the processing flow, and handles incoming messages. |
| `src/index_alerts/config.py` | Reads and validates broker credentials, Telegram/Slack destinations, Supertrend settings, and dashboard port. |
| `src/index_alerts/logic.py` | Contains the one-minute candle builder and the Supertrend calculation. It has no network calls. |
| `src/index_alerts/alerts.py` | Delivers alert messages to Telegram and Slack. |
| `src/index_alerts/dashboard.py` | Runs the local HTTP server, serves the embedded webpage and its JSON endpoint, and stores the latest 500 alerts in memory. |
| `src/index_alerts/__init__.py` | Package description. |
| `.env.example` | Template listing the environment variables needed to configure the service. Copy it to `.env` and fill in your own credentials. |
| `tests/test_logic.py` | Tests candle aggregation and Supertrend calculation. |
| `pyproject.toml` | Python package metadata, dependencies, and the `index-alerts` command definition. |
| `README.md` | Setup and run instructions. |
| `Pilot.md` | Short summary of pilot behavior and limitations. |

## How to view alerts

The dashboard starts when the service starts. Open:

```text
http://127.0.0.1:8080
```

The page and its HTML are served by `src/index_alerts/dashboard.py`; there is no separate `.html` file. The server binds to localhost. It shows the latest 500 successfully delivered alerts for the current process run; it does not save alert history to disk. Set `DASHBOARD_PORT` in `.env` to use a different port.

## Important settings

| Variable | Default | Description |
| --- | --- | --- |
| `SUPERTREND_PERIOD` | `10` | Number of candles used for the ATR period. |
| `SUPERTREND_MULTIPLIER` | `3` | Multiplier applied to ATR when calculating the Supertrend bands. |
| `DASHBOARD_PORT` | `8080` | Local webpage port. |
| `NEO_ENVIRONMENT` | `prod` | Kotak Neo API environment. |

The service also needs the Kotak Neo credentials and Telegram/Slack settings listed in `.env.example`. Treat `.env` as private because it contains account credentials and notification secrets.

## Run and test

```bash
python -m index_alerts
```

Run the unit tests from the project root with:

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```
