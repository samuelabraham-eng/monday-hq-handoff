"""Exercise the packaged demo on a fresh loopback port."""
import json
import unittest
from http.client import HTTPConnection
from threading import Thread

from monday.room_stream import ScreenStream
from run import create_server


class ServerFixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = create_server(account=getattr(cls, "account", None))
        cls.origin = f"http://127.0.0.1:{cls.server.server_port}"
        cls.thread = Thread(target=cls.server.serve_forever, args=(0.05,), daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.thread.join()
        cls.server.server_close()

    def request(self, method, path, body=None, **headers):
        conn = HTTPConnection(*self.server.server_address, timeout=5)
        try:
            conn.request(method, path, body=body, headers=headers)
            response = conn.getresponse()
            return response.status, response.headers, response.read()
        finally:
            conn.close()

    def post(self, text, **context):
        status, headers, body = self.request(
            "POST", "/respond", json.dumps({"text": text, **context}),
            Origin=self.origin, **{"Content-Type": "application/json"})
        self.assertEqual(status, 200)
        self.assertEqual(headers.get_content_type(), "application/json")
        return json.loads(body)

class LocalDemo(ServerFixture):
    def test_only_dashboard_assets_are_served(self):
        self.assertEqual(self.server.server_address[0], "127.0.0.1")
        for path in ("/", "/board.js", "/board.css", "/codex-room.js", "/demo.css", "/samples.js", "/demo.js"):
            with self.subTest(path=path):
                status, headers, body = self.request("GET", path)
                self.assertEqual(status, 200)
                self.assertTrue(body)
                self.assertIn("connect-src 'self'", headers["Content-Security-Policy"])
                self.assertIn("frame-ancestors 'none'", headers["Content-Security-Policy"])
        for path in ("/respond", "/run.py", "/../run.py", "/.git/config", "/monday/demo.py", "/board.js?x=1"):
            self.assertEqual(self.request("GET", path)[0], 404)

    def test_request_boundaries(self):
        self.assertEqual(self.request("GET", "/", Host="localhost")[0], 403)
        good = {"Content-Type": "application/json", "Origin": self.origin}
        for status, path, body, headers in [
            (403, "/respond", "{}", {"Content-Type": "application/json"}),
            (403, "/respond", "{}", {**good, "Origin": "null"}),
            (403, "/respond", "{}", {**good, "Host": "localhost"}),
            (415, "/respond", "{}", {"Origin": self.origin}),
            (404, "/board.js", "{}", good),
            (400, "/respond", "{", good),
            (400, "/respond", "[]", good),
            (400, "/respond", '{"text":"Graph it", "surface":[]}', good),
            (413, "/respond", " " * 65537, good),
        ]:
            with self.subTest(status=status, path=path):
                self.assertEqual(self.request("POST", path, body, **headers)[0], status)

    def test_visualization_requires_a_supplied_selection(self):
        answer = self.post("Compare North 12 hours and South 8 hours", surface={"kind": "board"})["answer"]
        self.assertIn("notice", self.post("Visualize it"))
        followup = self.post("Visualize it", surface={"kind": "answer"}, selected=answer)
        points = followup["answer"]["chart"]["points"]
        self.assertEqual([point["value"] for point in points], [12, 8])

    def test_preview_replays_stream_on_the_final_card(self):
        result = self.post("Preview gap")
        answer = result["answer"]
        self.assertEqual([p["value"] for p in answer["chart"]["points"]], [12, 8, 16])
        self.assertEqual(answer["card"]["summary"], "")
        card = {key: answer["card"][key] for key in ("summary", "kind", "title", "rows")}
        self.assertEqual(result["liveCard"], ScreenStream().feed(json.dumps(card)))


class LiveDashboard(ServerFixture):
    account = ("unused", {})

    def test_live_mode_and_cancellation_boundaries(self):
        code, headers, body = self.request("GET", "/")
        self.assertEqual(code, 200)
        self.assertIn(b'data-adapter="live"', body)
        self.assertIn("microphone=(self)", headers["Permissions-Policy"])
        for path in ("/live", "/cancel"):
            self.assertEqual(self.request("GET", path)[0], 404)
            self.assertEqual(self.request("POST", path, "{}")[0], 403)
            self.assertEqual(self.request("POST", path, "{}", Origin=self.origin,
                                          **{"Content-Type": "application/json"})[0], 400)

    def test_local_navigation_over_stream(self):
        code, headers, body = self.request(
            "POST", "/live", json.dumps({"id": "a" * 36, "text": "Previous result"}),
            Origin=self.origin, **{"Content-Type": "application/json"})
        self.assertEqual(code, 200)
        self.assertEqual(headers.get_content_type(), "application/x-ndjson")
        self.assertEqual(json.loads(body), {"result": {"navigate": -1}})
        self.assertFalse(self.server.active)
