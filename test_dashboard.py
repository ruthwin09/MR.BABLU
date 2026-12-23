import http.client
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
import tkinter as tk

import bablu
from dashboard import Dashboard, valid
from panel import Panel


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.send = Mock()
        self.board = Dashboard(self.send)
        self.addCleanup(self.board.close)

    def http(self, path, data=None, **headers):
        url = self.board.start()
        self.assertTrue(url.startswith("http://127.0.0.1:"))
        options = {"Authorization": "Bearer "+self.board.key, "Content-Type":"application/json",
                   "Origin":"http://"+self.board.host, **headers}
        connection = http.client.HTTPConnection(self.board.host,timeout=3)
        try:
            connection.request("GET" if data is None else "POST",path,
                               None if data is None else json.dumps(data),options)
            reply = connection.getresponse()
            return reply.status,reply.read()
        finally:
            connection.close()

    def test_loopback_and_permissions(self):
        cmd = dict(action="command",value="Open Chrome")
        self.assertEqual(self.http("/state",Authorization="")[0],403)
        self.assertEqual(self.http("/state",Host="example.com")[0],403)
        self.assertEqual(self.http("/action",cmd,Origin="https://example.com")[0],403)
        self.assertEqual(self.http("/action",cmd,Authorization="Bearer wrong")[0],403)
        self.assertEqual(self.http("/action",dict(action="shell"))[0],400)
        self.assertEqual(self.http("/../bablu.py")[0],404)
        self.send.assert_not_called()
        self.assertEqual(self.http("/action",cmd)[0],202)
        self.send.assert_called_once_with("dashboard",cmd)

    def test_assets_no_private_data(self):
        self.board.record("private chat")
        for path in ("/","/app.js","/app.css","/sky.svg","/scout.png"):
            status,body = self.http(path)
            self.assertEqual(status,200)
            self.assertNotIn(self.board.key.encode(),body)
            self.assertNotIn(b"private chat",body)
        self.assertIn(b'id="suit"',self.http("/")[1])

    def test_boundaries(self):
        for data in (dict(action="setting",name="delay",value=True),
                     dict(action="setting",name="mic",value=1),
                     dict(action="setting",name="delay",value=60),
                     dict(action="remind",when="2001-01-01",value="Work"),
                     dict(action="command",value="  "),dict(action="command",value="a"*2001)):
            self.assertFalse(valid(data))
        self.assertTrue(valid(dict(action="setting",name="mic",value=False)))
        for n in range(114):
            self.board.record(str(n))
        self.assertEqual(len(self.board.history),100)
        self.assertEqual(self.board.history[0]["text"],"14")

    def test_desktop_panel_and_history(self):
        with tempfile.TemporaryDirectory() as directory:
            root = tk.Tk()
            self.addCleanup(root.destroy)
            opened = Mock()
            ui = Panel(root,SimpleNamespace(right=900,bottom=680),Path(directory)/"settings.json",
                       Mock(),Mock(),tk.StringVar(),Mock(),opened,self.board.history.clear)
            ui.open()
            root.update()
            for button in (ui.dashboard,ui.restart,ui.switch):
                self.assertTrue(button.winfo_viewable())
                self.assertGreaterEqual(button.winfo_width(),button.winfo_reqwidth())
            ui.dashboard.invoke()
            opened.assert_called_once()
            self.board.record("hello")
            ui.clear()
            self.assertFalse(self.board.history)
            for timer in root.tk.call("after","info"):
                root.after_cancel(timer)

    def test_routes_through_desktop(self):
        app = Mock()
        self.board.apply(app,dict(action="command",value="search music in YouTube"))
        app.dispatch.assert_called_once_with("typed","search music in YouTube")
        app.agenda.pending.return_value = [(1,600,"new task")]
        self.board.apply(app,dict(action="dismiss",value=1,due=500))
        app.agenda.dismiss.assert_not_called()
        self.board.apply(app,dict(action="dismiss",value=1,due=600))
        app.agenda.dismiss.assert_called_once_with(1)

    @patch("bablu.open_dashboard")
    def test_voice_launcher(self,open_web):
        with patch.multiple(bablu,create=True,voice_only=True,log=Mock(),show=Mock(),pet=Mock()):
            bablu.command("Open Bablu dashboard")
        open_web.assert_called_once_with()
