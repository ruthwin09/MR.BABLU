import tempfile
import unittest
from pathlib import Path
from datetime import datetime
from unittest.mock import patch
from reminders import parse, Agenda
import actions, brain, voice


class Tests(unittest.TestCase):
    now = datetime(2026,12,20,14,10)

    def test_next(self):
        self.assertEqual(parse("Remind me at 3.00 to work",self.now)[0].hour,15)
        self.assertEqual(parse("Remind me at 3 AM to work",self.now)[0].day,21)
        self.assertEqual(parse("Remind me at 12 PM to work",self.now)[0].hour,12)
        self.assertRaises(ValueError,parse,"remind me at 33:00 to work")

    def test_persist(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder)/"tasks"
            a = Agenda(db)
            a.add(*parse("remind me in 5 minutes to study",self.now))
            a.db.close()
            b = Agenda(db)
            key, due, task = b.pending()[0]
            self.assertEqual((due,task),(self.now.timestamp()+300,"study"))
            b.dismiss(key)
            self.assertFalse(b.pending())
            b.db.close()

    def test_wake(self):
        self.assertFalse(voice.wake("hello there"))
        s = "Hey, Bablu! Open YouTube"
        self.assertEqual(s[voice.wake(s).end():],"Open YouTube")

    @patch("actions.os.startfile", side_effect=OSError)
    @patch("actions.webbrowser.open")
    def test_launch(self, browser, shell):
        actions.launch("YouTube")
        browser.assert_called_once_with("https://www.youtube.com/")
        self.assertRaises(ValueError,actions.launch,"cmd.exe")

    @patch("brain.ask",return_value='{"action":"shell","value":"exit"}')
    def test_planner(self, ask):
        self.assertRaises(ValueError,brain.plan,"execute")

    @patch("brain.ask",return_value="print(42)")
    def test_patch(self, ask):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)/"example.py"
            p.write_bytes(b"print(42")
            path, old, new, diff = actions.repair(p,"fix")
            self.assertIn("+print(42)",diff)
            backup = actions.apply(path,old,new)
            self.assertEqual(backup.read_bytes(),old)
            self.assertEqual(p.read_bytes(),new)
            self.assertRaises(ValueError,actions.apply,path,old,new)
