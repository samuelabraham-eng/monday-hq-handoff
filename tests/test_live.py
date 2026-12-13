"""Offline checks for live mode. Synthetic app-server pipes only, no login or CLI."""
import io
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch

from monday import live

CARD = {"summary": "Two regions.", "kind": "comparison", "title": "Hours",
        "rows": [{"label": "North", "detail": "12 hours"}, {"label": "South", "detail": "8 hours"}]}
VISIBLE = {"kind": "answer", "title": "Hours", "labels": ["North", "South"]}
PANEL = {"kind": "answer", "public": True, "card": CARD}
BOARD = {"kind": "board"}
QUESTION = "Graph North 12 hours and South 8 hours"
TEXT = json.dumps(CARD)
ITEM = {"type": "agentMessage", "phase": "final_answer", "id": "answer"}


def event(method, **fields):
    return {"method": method, "params": {"threadId": "room", "turnId": "turn", **fields}}


def complete(status="completed", items=()):
    return event("turn/completed", turn={"id": "turn", "status": status, "items": list(items)})


class LiveInput(unittest.TestCase):
    def test_only_selected_public_text_is_sent(self):
        card = {**CARD, "metadata": "discard", "rows": [{**r, "extra": "discard"} for r in CARD["rows"]]}
        panel = {**PANEL, "card": card, "history": ["discard"], "tools": ["discard"]}
        local, prompt = live.prepare("Hey Monday, Why the difference?", VISIBLE, panel)
        self.assertIsNone(local)
        self.assertEqual(json.loads(prompt), {"question": "Why the difference?", "visible_card": CARD})
        for hidden in ({"public": False}, {"preview": {"name": "hidden"}}, {"kind": "working"}):
            _, prompt = live.prepare("Why the difference?", VISIBLE, {**panel, **hidden})
            self.assertEqual(json.loads(prompt), {"question": "Why the difference?"})
        for stale in (BOARD, {"kind": "answer"}, {**VISIBLE, "title": "Other"}):
            _, prompt = live.prepare("Why the difference?", stale, panel)
            self.assertEqual(json.loads(prompt), {"question": "Why the difference?"})

    def test_unavailable_surfaces_and_invalid_requests_stop_early(self):
        for kind in ("working", "preview", "private"):
            with self.assertRaises(live.LiveError):
                live.prepare(QUESTION, {"kind": kind}, PANEL)
        for question in ("  ", "x" * 601):
            with self.assertRaises(live.LiveError):
                live.prepare(question, BOARD, None)

    def test_controls_do_not_start_a_model_session(self):
        with patch.object(live, "Session") as session:
            for text, key in (("Make the title blue", "transform"), ("Undo that", "transform"),
                              ("Previous result", "navigate"), ("Close out", "dismiss"),
                              ("Visualize it", "answer")):
                reply = live.respond(None, text, VISIBLE, PANEL, self.fail, threading.Event())
                self.assertIn(key, reply)
            session.assert_not_called()

    def test_numbers_and_text_size_are_different_requests(self):
        action, prompt = live.prepare("Double the first value", VISIBLE, PANEL)
        self.assertIsNone(action)
        self.assertIn("visible_card", json.loads(prompt))
        resize, prompt = live.prepare("Make the title bigger", VISIBLE, PANEL)
        self.assertEqual(resize["transform"]["op"], "larger")
        self.assertIsNone(prompt)

    def test_cli_environment_excludes_other_credentials_and_overrides(self):
        fake = {"PATH": "example", "CODEX_HOME": "old", "OPENAI_API_KEY": "discard",
                "CODEX_API_KEY": "discard", "OPENAI_BASE_URL": "discard", "PYTHONPATH": "discard"}
        with tempfile.TemporaryDirectory() as folder, patch.object(Path, "home", return_value=Path(folder)), \
                patch.object(live.os, "environ", fake):
            env = live.cli_env()
            self.assertEqual(env["PATH"], "example")
            self.assertTrue(Path(env["CODEX_HOME"]).is_relative_to(Path(folder)))
            self.assertNotIn("discard", env.values())


class LiveEvents(unittest.TestCase):
    def test_split_rows_hide_unfinished_fields_and_ignore_other_items(self):
        events = [
            event("item/started", item={**ITEM, "phase": "commentary", "id": "comment"}),
            event("item/agentMessage/delta", itemId="comment", delta=TEXT),
            event("item/started", item=ITEM),
            event("item/agentMessage/delta", itemId="other", delta=TEXT),
            event("item/agentMessage/delta", threadId="other", itemId="answer", delta=TEXT),
            event("item/agentMessage/delta", turnId="old", itemId="answer", delta=TEXT),
            event("turn/completed", turn={"id": "old", "status": "failed"}),
        ]
        # End the first two chunks inside detail fields.
        first, second = TEXT.index("12 hours") + 1, TEXT.index("8 hours") + 1
        events.extend(event("item/agentMessage/delta", itemId="answer", delta=chunk)
                      for chunk in (TEXT[:first], TEXT[first:second], TEXT[second:]))
        events.extend([event("item/completed", item={**ITEM, "text": TEXT}),
                       event("item/completed", item={**ITEM, "phase": "commentary", "text": "ignore"}),
                       complete()])
        previews = []
        self.assertEqual(live.collect(events, "room", "turn", previews.append), CARD)
        self.assertEqual(previews, [{**CARD, "rows": CARD["rows"][:n]} for n in range(3)])

    def test_aborted_or_missing_terminal_events_never_return_a_card(self):
        for events in ([], [complete("failed")], [complete("interrupted")],
                       [event("item/completed", item={**ITEM, "text": TEXT})]):
            with self.assertRaises(live.LiveError) as caught:
                live.collect(events, "room", "turn", self.fail)
            self.assertEqual(str(caught.exception), live.UNAVAILABLE)

    def test_reject_invalid_final_data_without_echoing_it(self):
        for text in ("invalid", "x" * 8193, json.dumps({**CARD, "title": "<tag>"}),
                     json.dumps({**CARD, "summary": "line\nbreak"}),
                     json.dumps({**CARD, "rows": CARD["rows"] * 4})):
            with self.assertRaises(live.LiveError) as caught:
                live.collect([complete(items=[{**ITEM, "text": text}])], "room", "turn", self.fail)
            self.assertEqual(str(caught.exception), live.BAD_REPLY)


class SyntheticRPC(unittest.TestCase):
    """Replay ordered stdout lines and inspect every outbound message."""

    def setUp(self):
        patcher = patch.object(live.subprocess, "Popen", side_effect=self.fake_process)
        self.spawn = patcher.start()
        self.addCleanup(patcher.stop)
        self.requests = []
        self.account = {"type": "chatgpt"}
        self.settings = {}
        self.app = {"id": "sample", "enabled": False, "callable": False}
        self.events = [complete(items=[{**ITEM, "text": TEXT}])]

    def fake_process(self, argv, **options):
        cwd = options["cwd"]
        self.assertIn("stdio://", argv)
        self.assertFalse(options.get("shell"))
        self.assertEqual(list(Path(cwd).iterdir()), [])
        setup = {"thread": {"id": "room", "ephemeral": True, "cwd": cwd},
                 "sandbox": {"type": "readOnly", "networkAccess": False},
                 "modelProvider": "openai", "approvalPolicy": "never", "runtimeWorkspaceRoots": [],
                 "instructionSources": [], "cwd": cwd, **self.settings}
        results = [{}, {"account": self.account}, {"config": {"mcp_servers": {"sample": {}}}},
                   {"apps": [{"id": "sample"}]}, setup, {"apps": [self.app]}]
        lines = [{"id": n, "result": result} for n, result in enumerate(results, 1)]
        # The first stream events can arrive before turn/start returns its ID.
        lines += [event("item/started", item=ITEM),
                  event("item/agentMessage/delta", itemId="answer", delta=TEXT),
                  {"id": 7, "result": {"turn": {"id": "turn"}}}, *self.events]
        proc = Mock()
        proc.stdout = io.BytesIO(b"".join(json.dumps(msg).encode() + b"\n" for msg in lines))
        requests = []
        self.requests.append(requests)
        proc.stdin.write.side_effect = lambda data: requests.append(json.loads(data))
        proc.poll.return_value = None
        return proc

    def ask(self, text=QUESTION, cancelled=None):
        self.previews = []
        return live.respond(("fake-cli", {}), text, BOARD, None,
                            self.previews.append, cancelled or threading.Event())

    def test_fresh_ephemeral_thread_and_no_reused_history(self):
        response = self.ask()
        self.assertEqual(response["source"], "codex")
        self.assertEqual([p["value"] for p in response["answer"]["chart"]["points"]], [12, 8])
        self.assertEqual(self.previews, [CARD])
        self.ask("What causes fog?")
        self.assertEqual(self.spawn.call_count, 2)
        paths = [call.kwargs["cwd"] for call in self.spawn.call_args_list]
        self.assertNotEqual(paths[0], paths[1])
        self.assertTrue(all(not Path(path).exists() for path in paths))
        for requests, question in zip(self.requests, (QUESTION, "What causes fog?")):
            self.assertEqual([m["method"] for m in requests], [
                "initialize", "initialized", "account/read", "config/read",
                "app/installed", "thread/start", "app/installed", "turn/start"])
            setup, turn = requests[5]["params"], requests[-1]["params"]
            self.assertTrue(setup["ephemeral"])
            self.assertEqual(setup["approvalPolicy"], "never")
            self.assertEqual(setup["sandbox"], "read-only")
            self.assertEqual(setup["runtimeWorkspaceRoots"], [])
            for flag in ("apps", "shell_tool", "memories", "plugins", "hooks", "multi_agent"):
                self.assertIs(setup["config"]["features." + flag], False)
            self.assertFalse(setup["config"]["apps.sample.enabled"])
            self.assertFalse(setup["config"]["mcp_servers"]["sample"]["enabled"])
            self.assertEqual(turn["outputSchema"], live.SCHEMA)
            self.assertEqual(json.loads(turn["input"][0]["text"]), {"question": question})

    def test_refuse_unexpected_account_or_capabilities_before_prompt(self):
        for settings, account, app, expected in [
            ({}, {"type": "apiKey"}, self.app, live.SIGN_IN),
            ({"sandbox": {"type": "readOnly", "networkAccess": True}}, self.account, self.app, live.BAD_SETUP),
            ({"instructionSources": ["other"]}, self.account, self.app, live.BAD_SETUP),
            ({"runtimeWorkspaceRoots": ["other"]}, self.account, self.app, live.BAD_SETUP),
            ({}, self.account, {**self.app, "callable": True}, live.BAD_SETUP),
        ]:
            self.settings, self.account, self.app = settings, account, app
            with self.assertRaises(live.LiveError) as caught:
                self.ask()
            self.assertEqual(str(caught.exception), expected)
            self.assertNotIn("turn/start", [m["method"] for m in self.requests[-1]])

    def test_refuse_server_requests_and_interrupt_active_turn(self):
        for method in ("item/tool/call", "item/commandExecution/requestApproval", "item/tool/requestUserInput"):
            self.events = [{"id": 99, "method": method, "params": {}}]
            with self.assertRaises(live.LiveError) as caught:
                self.ask()
            self.assertEqual(str(caught.exception), live.BAD_SETUP)
            self.assertEqual(self.requests[-1][-1]["method"], "turn/interrupt")
            self.assertFalse(any(m.get("id") == 99 for m in self.requests[-1]))

    def test_cancellation_and_closed_pipe_fail_without_answer(self):
        cancelled = threading.Event()
        cancelled.set()
        with self.assertRaises(live.LiveError):
            self.ask(cancelled=cancelled)
        self.assertEqual(self.previews, [])
        self.events = []
        with self.assertRaises(live.LiveError) as caught:
            self.ask()
        self.assertEqual(str(caught.exception), live.UNAVAILABLE)

    def test_block_unexpected_tool_items_even_without_approval_requests(self):
        for item_type in ("commandExecution", "mcpToolCall", "webSearch", "fileChange", "unknown"):
            with self.subTest(item=item_type):
                self.events = [event("item/started", item={"type": item_type, "id": "tool"}),
                               complete(items=[{**ITEM, "text": TEXT}])]
                with self.assertRaises(live.LiveError) as caught:
                    self.ask()
                self.assertEqual(str(caught.exception), live.BAD_SETUP)
                self.assertEqual(self.requests[-1][-1]["method"], "turn/interrupt")
