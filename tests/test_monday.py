"""Offline examples for typed Monday commands, charts, edits and live cards."""
import json
import unittest

from monday.demo import respond
from monday.room_first_view import first_view
from monday.room_history import History
from monday.room_stream import ScreenStream
from monday.room_surface import Surface
from monday.room_visual import Card, chart_data, render


COMPARE = "Compare North 12 hours and South 8 hours"
BOARD = {"kind": "board"}
VIEW = {"kind": "answer", "title": "Comparison", "labels": ["North", "South"],
        "surfaceId": "00000000-0000-0000-0000-000000000001"}


class MondayCommands(unittest.TestCase):
    def test_visualize_selected_comparison(self):
        first = respond(COMPARE, BOARD, None)["answer"]
        self.assertIsNone(first["chart"])
        self.assertTrue(first["public"])
        first["card"]["extra"] = "discard this"
        visual = respond("Hey Monday, visualize it.", VIEW, first)["answer"]
        self.assertNotIn("extra", visual["card"])
        self.assertEqual(visual["rows"], first["rows"])
        self.assertEqual(visual["chart"], {"unit": "hours", "points": [
            {"label": "North", "detail": "12 hours", "value": 12},
            {"label": "South", "detail": "8 hours", "value": 8},
        ]})
        self.assertIsNone(first["chart"])

    def test_graph_immediately_with_spoken_numbers(self):
        phrase = "Graph apples ten, oranges twenty and pears eight."
        panel = respond(phrase, BOARD, None)["answer"]
        self.assertEqual([p["value"] for p in panel["chart"]["points"]], [10, 20, 8])

    def test_fresh_numbers_override_same_labels_on_screen(self):
        prior = respond(COMPARE, BOARD, None)["answer"]
        panel = respond("Visualize North 18 hours and South 12 hours", VIEW, prior)["answer"]
        self.assertEqual([p["value"] for p in panel["chart"]["points"]], [18, 12])

    def test_checklist_without_fake_values(self):
        card = respond("Make a checklist with lens, lights and tripod", BOARD, None)["answer"]
        self.assertEqual([r["label"] for r in card["rows"]], ["lens", "lights", "tripod"])
        self.assertIsNone(card["chart"])
        self.assertIn("notice", respond("Graph it", {"kind": "answer"}, card))

    def test_local_edits_keep_render_id(self):
        for phrase, payload in (
            ("Make the title blue", {"op": "style", "target": "title", "style": {"color": "blue"}}),
            ("Make it bigger", {"op": "larger", "target": "primary", "amount": 1}),
            ("Undo that", {"op": "undo", "target": "all"}),
            ("Make South smaller", {"op": "smaller", "target": "South", "amount": 1}),
        ):
            with self.subTest(phrase=phrase):
                self.assertEqual(respond(phrase, VIEW, None),
                                 {"transform": {**payload, "surfaceId": VIEW["surfaceId"]}})

    def test_history_and_close(self):
        self.assertEqual(respond("Previous result", VIEW, None), {"navigate": -1})
        self.assertEqual(respond("Next answer", VIEW, None), {"navigate": 1})
        self.assertEqual(respond("Hey Monday, close out", VIEW, None), {"dismiss": True})
        history = History()
        for index in range(7):
            panel = respond(COMPARE, BOARD, None)["answer"]
            panel["title"] = panel["card"]["title"] = str(index)
            history.push(Card.from_panel(panel["card"]), None, panel)
        self.assertEqual(history.position, {"index": 6, "count": 6})
        self.assertEqual(history.select(-1).card.title, "5")
        history.clear()
        self.assertIsNone(history.select(-1))

    def test_private_or_mismatched_selection_is_never_replayed(self):
        panel = respond(COMPARE, BOARD, None)["answer"]
        for surface, selected in (
            (VIEW, None), (VIEW, {**panel, "public": False}),
            (VIEW, {**panel, "preview": {"name": "hidden"}}),
            ({"kind": "private"}, panel), ({**VIEW, "title": "Other"}, panel),
        ):
            with self.subTest(surface=surface):
                self.assertIn("notice", respond("Visualize it", surface, selected))
        self.assertFalse(Surface.read({"kind": "private", "title": "hidden"}).title)

    def test_unavailable_actions_are_noops(self):
        panel = respond(COMPARE, BOARD, None)["answer"]
        for phrase in ("Show it as a chart and email it", "Make it a pie chart",
                       "Show my calendar", "Open a file", "Never make it blue"):
            with self.subTest(phrase=phrase):
                self.assertIn("notice", respond(phrase, VIEW, panel))


class ChartRules(unittest.TestCase):
    def test_incompatible_quantities_or_identifiers_stay_text(self):
        for phrase in ("Graph North 2 hours and South 30 minutes",
                       "Graph arrival times: North 7 AM and South 9 AM",
                       "Graph booking IDs: North 12345, South 54321",
                       "Graph A 1, B 2, C 3, D 4, E 5, F 6 and G 7",
                       "Graph North about 10 and South around 5"):
            with self.subTest(phrase=phrase):
                self.assertIsNone(chart_data(first_view(phrase)))
                self.assertIn("notice", respond(phrase, BOARD, None))

    def test_signed_bars_share_zero_and_keep_exact_labels(self):
        card = first_view("Plot returns: North negative seven percent and South +21 percent")
        chart = chart_data(card)
        self.assertEqual(chart["unit"], "%")
        self.assertEqual([p["value"] for p in chart["points"]], [-7, 21])
        html = render(Card.from_panel(card))
        self.assertIn("-7 percent", html)
        self.assertIn("+21 percent", html)
        self.assertEqual(html.count('class="zero" style="left:25.000000%"'), 2)

    def test_text_is_escaped_in_rendered_cards(self):
        card = first_view("Make a checklist with lens, lights and tripod")
        card["rows"][0]["detail"] = "<em>lens</em>"
        self.assertIn("&lt;em&gt;lens&lt;/em&gt;", render(Card.from_panel(card)))


class LiveCards(unittest.TestCase):
    def test_completed_rows_only_across_chunk_boundaries(self):
        card = {"summary": "Three regions.", "kind": "comparison", "title": "Hours",
                "rows": [{"label": label, "detail": value}
                         for label, value in (("North", "12"), ("South", "8"), ("East", "5"))]}
        text = json.dumps({**card, "extra": "never display"})
        for stride in (1, 8, 23, 300):
            with self.subTest(stride=stride):
                stream = ScreenStream()
                seen = [result for i in range(0, len(text), stride)
                        if (result := stream.feed(text[i:i + stride]))]
                self.assertEqual(seen[-1], card)
                for panel in seen:
                    self.assertEqual(panel["rows"], card["rows"][:len(panel["rows"])])
                    self.assertNotIn("extra", panel)

    @unittest.expectedFailure
    def test_empty_summary_should_still_stream_valid_rows(self):
        """Known gap. The final card supports rows with no summary, the stream drops them."""
        card = {"summary": "", "kind": "comparison", "title": "Hours",
                "rows": [{"label": "North", "detail": "12"}, {"label": "South", "detail": "8"}]}
        self.assertIsNotNone(Card.from_panel(card))
        self.assertIsNotNone(chart_data(card))
        self.assertEqual(ScreenStream().feed(json.dumps(card)), card)


if __name__ == "__main__":
    unittest.main()
