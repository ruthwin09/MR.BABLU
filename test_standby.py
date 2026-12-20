import tkinter as tk
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch
import actions
import brain
from companion import Companion


class Startup(TestCase):
    def test_standby(self):
        root = tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        pet = Companion(root,SimpleNamespace(right=960,bottom=640),lambda *_:None,standby=True)
        self.assertFalse(root.winfo_children())
        for _ in range(2):
            pet.reveal()
            pet.tick(True,False,False)
            root.update()
            self.assertTrue(pet.native.win.winfo_viewable())
            self.assertEqual(pet.state,"listening")
            pet.conceal()
            root.update()
            self.assertFalse(root.winfo_children())

    @patch("actions.os.startfile", side_effect=OSError)
    @patch("actions.webbrowser.open")
    def test_browser(self,browser,shell):
        actions.launch("google c++ tutorial")
        browser.assert_called_with("https://www.google.com/search?q=c%2B%2B+tutorial")
        actions.launch("youtube piano lessons")
        browser.assert_called_with("https://www.youtube.com/results?search_query=piano+lessons")
        browser.return_value = False
        self.assertRaises(OSError,actions.launch,"google")

    @patch("brain.inventory",return_value={"phi4-mini:latest","qwen3.5:4b"})
    @patch("brain.generate",side_effect=[OSError(),"8"])
    def test_failover(self,generate,inventory):
        self.assertEqual(brain.ollama("math","5+3"),"8")
        self.assertEqual(generate.call_count,2)

    @patch.object(brain,"_tags",None)
    @patch.object(brain,"_refresh",0)
    @patch("brain.request",side_effect=OSError())
    def test_retry_delay(self,request):
        for _ in range(3):
            self.assertRaises(ConnectionError,brain.inventory)
        request.assert_called_once()
