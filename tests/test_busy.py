"""Characterize the busy transcript gate independently of the renderer."""
import unittest

from diagnostics.busy import working_followup
from monday.room_surface import Surface, edit


class BusyDisplayTests(unittest.TestCase):
    def test_undo_is_understood_but_gated_after_expiry(self):
        view = Surface(kind="answer", title="Sample")
        self.assertEqual(edit("Undo that", view)["op"], "undo")
        self.assertTrue(working_followup("Undo that", conversation_open=True))
        self.assertFalse(working_followup("Undo that", conversation_open=False))
        self.assertTrue(working_followup("Hey Monday, undo that", conversation_open=False))
        self.assertTrue(working_followup("Undo that", listen_window=True))

    def test_explicit_edits_survive_expiry(self):
        for phrase in ("Visualize it", "Make the title blue", "Previous result", "Close out"):
            with self.subTest(phrase=phrase):
                self.assertTrue(working_followup(phrase, conversation_open=False))

    def test_background_comment_stays_ignored(self):
        for state in (True, False):
            self.assertFalse(working_followup("The blue bar looks nice", conversation_open=state))
            self.assertFalse(working_followup("They said hey Monday, undo that", conversation_open=state))
