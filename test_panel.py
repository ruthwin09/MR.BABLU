import tkinter as tk
import unittest
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch, Mock
import bablu
from panel import Panel
from companion import Native


class PanelTest(unittest.TestCase):
    def test_pet_prompt_and_settings(self):
        with tempfile.TemporaryDirectory() as d:
            root = tk.Tk()
            def cleanup():
                for timer in root.tk.call("after","info"):
                    root.tk.call("after","cancel",timer)
                root.destroy()
            self.addCleanup(cleanup)
            rect = SimpleNamespace(right=820,bottom=600)
            path = Path(d)/"settings.json"
            status = tk.StringVar(value="Test")
            restart = Mock()
            ui = Panel(root,rect,path,lambda t:bablu.dispatch("typed",t),lambda *_:None,status,restart)
            ui.save("speak",False)
            with patch.multiple(bablu,create=True,root=root,voice_only=True,panel=ui,status=status,pet=Mock()):
                pet = Native(root,rect,bablu.dispatch,SimpleNamespace(state="idle"))
                root.update()
                self.assertFalse(root.winfo_viewable())
                pet.label.event_generate("<Button-1>",x=40,y=50)
                root.update()
                self.assertTrue(root.winfo_viewable())
                self.assertTrue(ui.restart.winfo_viewable())
                self.assertEqual(ui.restart.cget("text"), "Restart")
                self.assertGreaterEqual(ui.restart.winfo_width(), ui.restart.winfo_reqwidth())
                ui.restart.invoke()
                restart.assert_called_once_with()
                ui.entry.insert(0,"What time is it")
                ui.entry.event_generate("<Return>")
                root.update()
                self.assertIn("You  /  What time is it",ui.history.get("1.0","end"))
                self.assertIn("It is ",ui.history.get("1.0","end"))
                ui.switch.invoke()
                root.update()
                self.assertTrue(ui.settings.winfo_viewable())
                self.assertTrue(ui.restart.winfo_viewable())
                self.assertGreaterEqual(ui.settings.winfo_height(),ui.settings.winfo_reqheight())
                ui.save("delay",26)
                ui.toggle()
                root.update()
                ui.entry.event_generate("<Escape>")
                root.update()
                self.assertFalse(root.winfo_viewable())
                ui.open()
                root.update()
                pet.label.focus_force()
                root.update()
                ui.blur()
                self.assertFalse(root.winfo_viewable())
                fresh = Panel(root,rect,path,None,None,status,restart)
                self.assertEqual(fresh.options["delay"],26)
                self.assertFalse(fresh.options["speak"])

