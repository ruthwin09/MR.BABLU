import tkinter as tk
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import bablu
from reply_bubble import ReplyBubble


class ReplyTests(unittest.TestCase):
    def test_position_visibility_and_full_reply(self):
        root = tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        rect = SimpleNamespace(left=0, top=0, right=1000, bottom=700)
        history = Mock()
        bubble = ReplyBubble(root, rect, history)
        bubble.show("My name is Bablu.")
        root.update()
        self.assertTrue(bubble.win.winfo_viewable())
        self.assertFalse(root.winfo_viewable())
        self.assertLessEqual(bubble.win.winfo_y() + bubble.win.winfo_height(), 700 - 108)
        self.assertEqual(bubble.label.cget("text"), "My name is Bablu.")
        long_reply = "This reply contains several sentences. " * 60
        bubble.show(long_reply)
        self.assertEqual(bubble.message, long_reply.strip())
        self.assertIn("Click to read full reply", bubble.label.cget("text"))
        bubble._open(None)
        history.assert_called_once()
        root.update()
        self.assertFalse(bubble.win.winfo_viewable())

    def test_log_shows_assistant_reply_not_user_prompt(self):
        bubble = Mock()
        panel = Mock(options={"text_replies": True, "speak": False})
        with patch.multiple(bablu, voice_only=True, bubble=bubble, panel=panel):
            bablu.log("You  /  What is your name?")
            bubble.show.assert_not_called()
            bablu.log("My name is Bablu.", True)
            bubble.show.assert_called_once_with("My name is Bablu.")
            panel.options["text_replies"] = False
            bablu.log("Second reply.")
            self.assertEqual(bubble.show.call_count, 1)
