from __future__ import annotations

import json
import logging
import threading
from collections import deque
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

logger = logging.getLogger("index_alerts.dashboard")

_PAGE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Index alerts</title>
  <style>
    :root { color-scheme: dark; font-family: system-ui, sans-serif; }
    body { margin: 0; background: #10151d; color: #e6edf3; }
    main { max-width: 1000px; margin: 48px auto; padding: 0 20px; }
    h1 { margin-bottom: 6px; font-size: 30px; }
    .subtle { color: #9aa8b7; margin: 0 0 26px; }
    .panel { overflow-x: auto; border: 1px solid #293342; border-radius: 12px; background: #161e29; }
    table { width: 100%; border-collapse: collapse; text-align: left; }
    th, td { padding: 14px 16px; border-bottom: 1px solid #293342; white-space: nowrap; }
    th { color: #9aa8b7; font-size: 12px; text-transform: uppercase; letter-spacing: .06em; }
    tbody tr:last-child td { border-bottom: 0; }
    .up { color: #46d39a; font-weight: 700; }
    .down { color: #ff7b72; font-weight: 700; }
    #empty { padding: 34px 16px; color: #9aa8b7; text-align: center; }
    #updated { margin-top: 12px; text-align: right; color: #768596; font-size: 12px; }
  </style>
</head>
<body>
  <main>
    <h1>Index alerts</h1>
    <p class="subtle">Live NIFTY 50 and SENSEX alerts - refreshes automatically</p>
    <section class="panel">
      <table>
        <thead><tr><th>Time (IST)</th><th>Index</th><th>Strategy</th><th>Signal</th><th>Price</th></tr></thead>
        <tbody id="alerts"></tbody>
      </table>
      <div id="empty" hidden>No alerts yet. New signals will appear here.</div>
    </section>
    <div id="updated"></div>
  </main>
  <script>
    const body = document.querySelector("#alerts");
    const empty = document.querySelector("#empty");
    const updated = document.querySelector("#updated");
    async function refresh() {
      const response = await fetch("/api/alerts", { cache: "no-store" });
      if (!response.ok) throw new Error(`Alert request failed: ${response.status}`);
      const alerts = await response.json();
      body.replaceChildren();
      empty.hidden = alerts.length > 0;
      for (const alert of alerts) {
        const row = document.createElement("tr");
        for (const value of [
          alert.timestamp, alert.symbol, alert.strategy,
          alert.direction.toUpperCase(), Number(alert.price).toLocaleString("en-IN", { minimumFractionDigits: 2 })
        ]) {
          const cell = document.createElement("td");
          cell.textContent = value;
          row.append(cell);
        }
        row.querySelector("td:nth-child(4)").className = alert.direction;
        body.append(row);
      }
      updated.textContent = `Updated ${new Date().toLocaleTimeString()}`;
    }
    refresh().catch(error => { updated.textContent = error.message; });
    setInterval(() => refresh().catch(error => { updated.textContent = error.message; }), 5000);
  </script>
</body>
</html>
"""


class AlertDashboard:
    def __init__(self, *, port: int = 8080) -> None:
        self._alerts: deque[dict[str, str | float]] = deque(maxlen=500)
        self._lock = threading.Lock()

        dashboard = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                if self.path == "/":
                    body = _PAGE.encode("utf-8")
                    content_type = "text/html; charset=utf-8"
                elif self.path == "/api/alerts":
                    body = json.dumps(dashboard.alerts()).encode("utf-8")
                    content_type = "application/json; charset=utf-8"
                else:
                    self.send_error(404)
                    return

                self.send_response(200)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, format: str, *args: object) -> None:
                logger.debug("Dashboard HTTP: " + format, *args)

        self._server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
        self._thread = threading.Thread(
            target=self._server.serve_forever,
            name="alert-dashboard",
            daemon=True,
        )

    def start(self) -> None:
        self._thread.start()
        logger.info("Alert dashboard available at http://127.0.0.1:%s", self._server.server_port)

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()
        self._thread.join()

    def record(
        self,
        *,
        strategy: str,
        symbol: str,
        direction: str,
        price: float,
        timestamp: datetime,
    ) -> None:
        alert = {
            "strategy": strategy,
            "symbol": symbol,
            "direction": direction,
            "price": price,
            "timestamp": timestamp.strftime("%Y-%m-%d %H:%M:%S IST"),
        }
        with self._lock:
            self._alerts.appendleft(alert)

    def alerts(self) -> list[dict[str, str | float]]:
        with self._lock:
            return list(self._alerts)
