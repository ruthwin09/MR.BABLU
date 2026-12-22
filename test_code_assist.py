import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
import code_assist as c


class RepairTests(unittest.TestCase):
    def test_intents(self):
        self.assertEqual(c.intent("search for errors and fix it"),"repair")
        self.assertEqual(c.intent("check my code without changing it"),"check")
        self.assertIsNone(c.intent("search google for how to fix errors"))
        self.assertIsNone(c.intent("type fix my code"))

    def test_backup_and_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"a.py"
            original=b"if True\r\n    print(1)\r\n"
            p.write_bytes(original)
            self.assertIn("Line 1",c.check(p))
            self.assertEqual(p.read_bytes(),original)
            self.assertEqual(c.repair(p,"fix")[0],"saved")
            self.assertEqual(next(p.parent.glob("*.bak")).read_bytes(),original)
            self.assertEqual(p.read_bytes(),original.replace(b"True",b"True:"))

    def test_invalid_prediction(self):
        with tempfile.TemporaryDirectory() as tmp, patch("brain.ask",return_value="let x = ;"):
            p=Path(tmp)/"a.js"
            p.write_text("let x = 1;")
            with self.assertRaises(ValueError):
                c.repair(p,"fix")
            self.assertEqual(p.read_text(),"let x = 1;")
