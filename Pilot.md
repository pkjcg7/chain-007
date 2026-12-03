# Pilot

## Goal

Monitor the NIFTY 50 and SENSEX indices through the Kotak Neo Python SDK and deliver breakout alerts to Telegram and Slack.

## Pilot behavior

- Subscribe to Kotak Neo's live index feed for `Nifty 50` (`nse_cm`) and `SENSEX` (`bse_cm`).
- Load the most recent completed daily candle for each index and use its high and low as the breakout levels.
- Evaluate live prices on weekdays from 9:15 to 15:30 IST at a configurable interval (60 seconds by default).
- Alert once per index, direction, and local trading day; optionally require a configurable percentage buffer beyond the level.
- Send alerts to both configured channels. Do not place trades.

## Limitations

- Requires Kotak Neo API credentials, a registered TOTP secret, and MPIN, plus Telegram and Slack delivery credentials.
- Requires the broker's SFeed and historical-data APIs to return index data for both subscriptions.
- A missed or unavailable feed/history response is treated as an error; it is not replaced with guessed levels.

See [README.md](README.md) for installation, configuration, and run instructions.
