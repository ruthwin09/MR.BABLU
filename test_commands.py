import unittest
from unittest.mock import Mock, patch
import bablu as app
from companion import REACTIONS


class Commands(unittest.TestCase):
    def setUp(self):
        for name in ("pet","root","log","show","agenda","worker","hide"):
            mock = patch.object(app,name,create=True)
            mock.start()
            self.addCleanup(mock.stop)
        app.paste_timer = app.review_box = None
        app.busy = False

    @patch("actions.launch")
    def test_apps(self, launch):
        for name, reaction in {"YouTube":"video","Google":"browse","GitHub":"coding",
                               "Gmail":"mail","Calculator":"math","Notepad":"typing"}.items():
            app.command("Open "+name)
            launch.assert_called_with(name.lower())
            app.pet.react.assert_called_with(reaction,2.8)
            self.assertIn(reaction,REACTIONS)

    def test_clock(self):
        app.command("Remind me at 3 PM to study")
        app.agenda.add.assert_called_once()
        app.pet.react.assert_called_with("clock",3)

    def test_tasks(self):
        for text, expected in [("math 4+5","math"),("code a loop","coding"),("chat explain gravity","chat")]:
            app.busy = False
            app.command(text)
            self.assertEqual(app.busy,expected)
        app.busy = False
        app.dispatch("capture","read screen")
        self.assertEqual(app.busy,"scan")
        app.dispatch("failed","offline")
        app.pet.react.assert_called_with("error",2.1)

    def test_countdown(self):
        app.paste("hello")
        app.command("cancel")
        app.root.after_cancel.assert_called_once()
        app.worker.assert_not_called()
        app.pet.react.assert_called_with("cancelled",1.5)

    @patch("actions.apply")
    @patch("bablu.review")
    def test_save_after_review(self, review, apply):
        app.dispatch("patch",("a.py",b"a",b"b","diff"))
        apply.assert_not_called()
        review.call_args.args[2]()
        apply.assert_called_once()
        app.pet.react.assert_called_with("done",2.5)

    def test_name(self):
        for text in ("whats your name","What's your name?","who are you","hello"):
            app.command(text)
            self.assertIn("Bablu",app.log.call_args.args[0])
            self.assertTrue(app.log.call_args.args[1])
        app.worker.assert_not_called()

    @patch("brain.request",side_effect=ConnectionRefusedError)
    @patch("local_chat.reply",return_value="New Delhi")
    def test_no_ollama(self,reply,request):
        self.assertEqual(app.brain.plan("Capital of India?"),("reply","New Delhi"))
        reply.assert_called_once_with("Capital of India?")

    @patch("actions.chrome_path",return_value="chrome.exe")
    @patch("actions.subprocess.Popen")
    def test_chrome(self, start, path):
        start.return_value.wait.return_value = 0
        for name in ("Chrome","Google Chrome","browser"):
            app.command("Open "+name)
            start.assert_called_with(["chrome.exe","--new-window","chrome://newtab/"])
        start.return_value.wait.return_value = 1
        app.command("Open Chrome")
        self.assertIn("could not start",app.log.call_args.args[0])
        path.return_value = None
        app.command("Open Chrome")
        self.assertIn("could not start",app.log.call_args.args[0])
