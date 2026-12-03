# Pilot

## Goal

Monitor the NIFTY 50 and SENSEX indices through the Kotak Neo Python SDK and deliver Supertrend alerts to Telegram and Slack.

## Pilot behavior

- Subscribe to Kotak Neo's live index feed for `Nifty 50` (`nse_cm`) and `SENSEX` (`bse_cm`).
- Monitor live prices on weekdays from 9:15 to 15:30 IST.
- Build one-minute candles from live prices and alert when Supertrend (ATR 10, multiplier 3 by default) changes direction.
- Serve a local dashboard containing the latest 500 alerts for the current process run.
- Send alerts to both configured channels. Do not place trades.

## Limitations

- Requires Kotak Neo API credentials, a registered TOTP secret, and MPIN, plus Telegram and Slack delivery credentials.
- Requires the broker's SFeed API to provide live index prices for both subscriptions.
- Supertrend warms up from live candles after startup, so it only alerts on a direction flip after the ATR period has been reached. The dashboard is bound to localhost and its in-memory alert history is not persisted.

See [README.md](README.md) for installation, configuration, and run instructions.
