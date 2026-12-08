"""App d'exemple : à remplacer par la vraie mini-app.

Montre le contrat de la plateforme : config par env, /health, logs JSON, arrêt propre.
Aucune dépendance externe (bibliothèque standard uniquement).
"""

import json
import logging
import os
import signal
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("PORT", "8080"))
LOG_LEVEL = os.environ.get("LOG_LEVEL", "info").upper()
SERVICE_NAME = os.environ.get("SERVICE_NAME", "mini-app")


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(record.created)),
            "level": record.levelname.lower(),
            "msg": record.getMessage(),
            "app": SERVICE_NAME,
        }
        entry.update(getattr(record, "extra_fields", {}))
        return json.dumps(entry, ensure_ascii=False)


handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(JsonFormatter())
log = logging.getLogger(SERVICE_NAME)
log.addHandler(handler)
log.setLevel(LOG_LEVEL)


class Handler(BaseHTTPRequestHandler):
    def _send(self, status: int, body: dict) -> None:
        payload = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/health":
            self._send(200, {"status": "ok"})
        elif self.path == "/":
            self._send(200, {"app": SERVICE_NAME, "message": "Hello from the mini-app template"})
        else:
            self._send(404, {"error": "not found"})

    def log_message(self, fmt: str, *args) -> None:
        # Journal d'accès en JSON ; /health ignoré pour ne pas noyer les logs.
        if self.path != "/health":
            log.info(
                "request",
                extra={"extra_fields": {"method": self.command, "path": self.path, "client": self.client_address[0]}},
            )


def main() -> None:
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)

    def on_signal(signum, _frame):
        log.info("shutdown", extra={"extra_fields": {"signal": signum}})
        # server.shutdown() bloque : à appeler hors du thread qui exécute serve_forever().
        threading.Thread(target=server.shutdown, daemon=True).start()

    signal.signal(signal.SIGTERM, on_signal)
    signal.signal(signal.SIGINT, on_signal)

    log.info("startup", extra={"extra_fields": {"port": PORT}})
    server.serve_forever()
    server.server_close()
    log.info("stopped")


if __name__ == "__main__":
    main()
