"""Tiny webhook receiver: Label Studio POSTs here every time an annotation is saved.
Uses only Python's built-in http.server (nothing to install)."""
import json
import logging
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
Path("logs").mkdir(exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)-7s %(message)s",
    handlers=[logging.FileHandler("logs/webhooks.log", encoding="utf-8"), logging.StreamHandler()],
)
log = logging.getLogger("webhook")
PORT = 5050
CLASSES = {"Person", "Car", "Animal"}


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        self.send_response(200)  # answer fast so Label Studio isn't kept waiting
        self.end_headers()
        try:
            event = json.loads(body)
        except json.JSONDecodeError:
            log.warning("received something that is not JSON")
            return

        action = event.get("action", "?")
        ann = event.get("annotation") or {}
        task = event.get("task") or {}
        image = str(task.get("data", {}).get("image", "?")).split("/")[-1].split("-", 1)[-1]  # drop random prefix
        boxes = [r for r in ann.get("result", []) if r.get("type") == "rectanglelabels"]
        log.info("%s | task %s | %s | %d box(es)", action, task.get("id"), image, len(boxes))

        # Instant QC on every save
        if not boxes:
            log.warning("    QC: annotation has NO boxes")
        for r in boxes:
            v = r["value"]
            name = v["rectanglelabels"][0]
            if name not in CLASSES:
                log.warning("    QC: unknown label '%s'", name)
            if v["width"] * v["height"] / 10000 < 0.001:
                log.warning("    QC: tiny %s box - check it", name)

    def log_message(self, *args):  # silence the default noisy access log
        pass


if __name__ == "__main__":
    log.info("Webhook listener running on http://127.0.0.1:%d  (Ctrl + C to stop)", PORT)
    try:
        HTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
    except KeyboardInterrupt:
        log.info("Webhook listener stopped")