"""Offline by default. A local user must explicitly launch --live for voice and Codex."""
import argparse
import subprocess
import threading
import webbrowser
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from monday import live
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
    "/review.js": "review.js",
    "/review.css": "review.css",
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

    def headers_for(self, status, mime, size=None):
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        if size is not None:
            self.send_header("Content-Length", str(size))
        else:
            self.send_header("Connection", "close")
            self.close_connection = True
        self.send_header("Content-Security-Policy", CSP)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        mic = "(self)" if self.server.account else "()"
        self.send_header("Permissions-Policy", f"camera=(), microphone={mic}, geolocation=()")
        self.end_headers()

    def reply(self, status, body=b"", mime="text/plain"):
        self.headers_for(status, mime, len(body))
        self.wfile.write(body)

    @property
    def authority(self):
        return f"127.0.0.1:{self.server.server_port}"

    def do_GET(self):
        if self.headers.get_all("Host") != [self.authority]:
            return self.reply(403)
        if self.path not in self.server.assets:
            return self.reply(404)
        asset = DASHBOARD / self.server.assets[self.path]
        if not asset.is_file() or asset.is_symlink():
            return self.reply(404)
        payload = asset.read_bytes()
        if self.path == "/" and self.server.account:
            payload = payload.replace(b"<html ", b'<html data-adapter="live" ', 1).replace(
                b"</head>", b'<link rel="stylesheet" href="voice.css"><script src="voice.js" defer></script></head>')
            payload = payload.replace(b"offline demo", b"Live")
        elif self.path == "/":
            payload = payload.replace(b"<html ", b'<html data-adapter="local" ', 1)
        self.reply(200, payload, TYPES[asset.suffix])

    def do_POST(self):
        if (self.headers.get_all("Host") != [self.authority] or
                self.headers.get_all("Origin") != ["http://" + self.authority]):
            return self.reply(403)
        if self.path != "/respond" and not (self.server.account and self.path in ("/live", "/cancel")):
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
            if self.path in ("/live", "/cancel"):
                request_id = data.get("id")
                if not isinstance(request_id, str) or len(request_id) != 36:
                    return self.reply(400)
                if self.path == "/cancel":
                    with self.server.guard:
                        if request_id in self.server.active:
                            self.server.active[request_id].set()
                    return self.reply(204)
            text, surface, selected = data.get("text"), data.get("surface", {}), data.get("selected")
            if (not isinstance(text, str) or not isinstance(surface, dict) or
                    (selected is not None and not isinstance(selected, dict))):
                return self.reply(400)
            if self.path == "/live":
                return self.ask_live(request_id, text, surface, selected)
            result = preview_gap() if text == "Preview gap" else respond(text, surface, selected)
            body = json.dumps(result, allow_nan=False).encode("utf-8")
        except (ValueError, TypeError, RecursionError, OverflowError):
            return self.reply(400)
        self.reply(200, body, "application/json")

    def ask_live(self, request_id, text, surface, selected):
        cancelled = threading.Event()
        with self.server.guard:
            if any(not stop.is_set() for stop in self.server.active.values()) or request_id in self.server.active:
                return self.reply(409)
            self.server.active[request_id] = cancelled

        def emit(message):
            payload = json.dumps(message, allow_nan=False).encode() + b"\n"
            self.wfile.write(payload)
            self.wfile.flush()

        try:
            self.headers_for(200, "application/x-ndjson")
            try:
                result = live.respond(self.server.account, text, surface, selected,
                                      lambda card: emit({"preview": card}), cancelled)
            except live.LiveError as exc:
                result = {"error": str(exc)}
            except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError, OverflowError):
                result = {"error": live.UNAVAILABLE}
            if not cancelled.is_set():
                emit({"result": result})
        except OSError:
            cancelled.set()
        finally:
            with self.server.guard:
                self.server.active.pop(request_id, None)


def create_server(account=None, port=0):
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.account = account
    server.assets = FILES.copy()
    if account:
        server.assets.update({"/voice.js": "voice.js", "/voice.css": "voice.css"})
    server.guard = threading.Lock()
    server.active = {}
    return server


def main():
    args = argparse.ArgumentParser(description=__doc__)
    mode = args.add_mutually_exclusive_group()
    mode.add_argument("--live", action="store_true", help="Use your own ChatGPT sign-in through Codex")
    mode.add_argument("--logout", action="store_true", help="Sign out of the Monday Codex profile")
    opts = args.parse_args()
    if opts.logout:
        live.launch_account(sign_out=True)
        return
    account = None
    if opts.live:
        print("Monday Live uses your ChatGPT plan through Codex. Use invented examples only.\n"
              "Questions and the selected answer go to OpenAI. Voice may use your browser’s speech service.\n"
              "No microphone access until you press Talk and allow it.", flush=True)
        account = live.launch_account()
    # Keep the live origin stable so the browser can find the reviewer's saved notes.
    with create_server(account, 43127 if account else 0) as server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print(url, flush=True)
        if account:
            print("Keep this window open. Press Ctrl+C here to stop Monday.", flush=True)
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            with server.guard:
                for event in server.active.values():
                    event.set()


if __name__ == "__main__":
    try:
        main()
    except live.LiveError as exc:
        raise SystemExit(str(exc)) from None
    except (OSError, subprocess.SubprocessError):
        raise SystemExit("Could not start. Close any other Monday launcher and check your Codex installation.") from None
