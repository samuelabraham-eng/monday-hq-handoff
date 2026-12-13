"""Local demo. Run with Python 3.10+ and open the printed URL."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from monday.demo import respond
from monday.room_stream import ScreenStream

DASHBOARD = Path(__file__).resolve().parent / "dashboard"
FILES = {
    "/": "TV14-board.html",
    "/board.css": "board.css",
    "/demo.css": "demo.css",
    "/board.js": "board.js",
    "/codex-room.js": "codex-room.js",
    "/samples.js": "samples.js",
    "/demo.js": "demo.js",
}
TYPES = {".html": "text/html", ".css": "text/css", ".js": "text/javascript"}
CSP = (
    "default-src 'none'; connect-src 'self'; script-src 'self'; "
    "style-src 'self' 'unsafe-inline'; img-src data:; form-action 'none'; "
    "frame-ancestors 'none'; base-uri 'none'"
)


def preview_gap():
    """Feed the same synthetic comparison into the final and incremental paths."""
    panel = respond("Graph studio hours: North 12 hours, South 8 hours and West 16 hours",
                    {"kind": "board"}, None)["answer"]
    card = {key: panel["card"][key] for key in ("summary", "kind", "title", "rows")}
    return {"answer": panel, "liveCard": ScreenStream().feed(json.dumps(card))}


class Handler(BaseHTTPRequestHandler):
    timeout = 10

    def log_message(self, *args):
        pass  # No request logs.

    def reply(self, status, body=b"", mime="text/plain"):
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Content-Security-Policy", CSP)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        self.end_headers()
        self.wfile.write(body)

    @property
    def authority(self):
        return f"127.0.0.1:{self.server.server_port}"

    def do_GET(self):
        if self.headers.get_all("Host") != [self.authority]:
            return self.reply(403)
        if self.path not in FILES:
            return self.reply(404)
        asset = DASHBOARD / FILES[self.path]
        if not asset.is_file() or asset.is_symlink():
            return self.reply(404)
        payload = asset.read_bytes()
        if self.path == "/":
            payload = payload.replace(b"<html ", b'<html data-adapter="local" ', 1)
        self.reply(200, payload, TYPES[asset.suffix])

    def do_POST(self):
        if (self.headers.get_all("Host") != [self.authority] or
                self.headers.get_all("Origin") != ["http://" + self.authority]):
            return self.reply(403)
        if self.path != "/respond":
            return self.reply(404)
        if self.headers.get_content_type() != "application/json":
            return self.reply(415)
        if "Transfer-Encoding" in self.headers or len(self.headers.get_all("Content-Length", [])) != 1:
            return self.reply(400)
        try:
            size = int(self.headers["Content-Length"])
            if not 0 < size <= 65536:
                return self.reply(413)
            data = json.loads(self.rfile.read(size).decode("utf-8"))
            if not isinstance(data, dict):
                return self.reply(400)
            text, surface, selected = data.get("text"), data.get("surface", {}), data.get("selected")
            if (not isinstance(text, str) or not isinstance(surface, dict) or
                    (selected is not None and not isinstance(selected, dict))):
                return self.reply(400)
            result = preview_gap() if text == "Preview gap" else respond(text, surface, selected)
            body = json.dumps(result, allow_nan=False).encode("utf-8")
        except (ValueError, TypeError, RecursionError, OverflowError):
            return self.reply(400)
        self.reply(200, body, "application/json")


def create_server():
    return ThreadingHTTPServer(("127.0.0.1", 0), Handler)


if __name__ == "__main__":
    with create_server() as server:
        print(f"http://127.0.0.1:{server.server_port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
