import unittest
from unittest.mock import patch, Mock, call
import threading
import youtube_box
import subprocess
import actions
import bablu


class TabTests(unittest.TestCase):
    def test_find_then_fly_then_type(self):
        for event in ("command","typed"):
            scout = Mock(active=False,enabled=True)
            with patch.multiple(bablu,create=True,pet=Mock(),show=Mock(),log=Mock(),
                                scout=scout,worker=Mock(),youtube_request=None,voice_only=True):
                bablu.dispatch(event,"Search Raj Shamani in YouTube")
                session = bablu.youtube_request
                self.assertEqual(session.topic,"Raj Shamani")
                bablu.worker.assert_called_once_with(session.locate,result="youtube_box")
                scout.start.assert_not_called()
                field = Mock(point=(410,95))
                session.submit = Mock(side_effect=lambda stop,follow:follow(1))
                bablu.dispatch("youtube_box",(session,field))
                scout.near.assert_called_once_with(field.point)
                session.submit.assert_not_called()
                _,work,done,failed = scout.start.call_args.args
                work(threading.Event())
                self.assertEqual(scout.follow.call_args_list,[call(field,0,"Raj Shamani",None),call(field,1,"Raj Shamani",None)])
                done(None)
                bablu.log.assert_called_with("Searched YouTube for Raj Shamani",True)

    @patch("youtube_box.desktop_focus.gui_info",return_value=Mock(hwndFocus=2))
    @patch("youtube_box.subprocess.Popen")
    @patch("actions.open_chrome")
    def test_new_tab_only_when_missing(self, chrome, spawn, info):
        for missing in (False, True):
            chrome.reset_mock()
            session = youtube_box.SearchBox("Raj Shamani")
            found = Mock()
            found.stdout.readline.side_effect = ["[42,400,75,300,40]", "typed", "typed [432.1,94.8]", "done"]
            absent = Mock()
            absent.stdout.readline.return_value = ""
            absent.wait.return_value = 10
            spawn.side_effect = [absent,found] if missing else [found]
            with patch.object(session.cancelled,"wait"):
                _,field = session.locate()
            self.addCleanup(session.close)
            self.assertEqual(field.point,(410,95))
            if missing:
                chrome.assert_called_once_with("https://www.youtube.com/")
            else:
                chrome.assert_not_called()
            found.stdin.write.assert_not_called()
            progress = Mock()
            session.submit(threading.Event(),progress)
            self.assertEqual(session.endpoint,(432,95))
            self.assertEqual(progress.call_args_list,[call(1),call(2)])
            self.assertEqual(found.stdin.write.call_count,3)

    def test_cancel_before_button(self):
        session = youtube_box.SearchBox("A")
        session.process = Mock()
        session.process.stdout.readline.return_value = "typed"
        stop = threading.Event()
        with self.assertRaises(ValueError):
            session.submit(stop,lambda n:stop.set())
        session.process.stdin.write.assert_called_once_with("next\n")

    @patch("actions.os.startfile")
    @patch("actions.reuse_youtube_tab",return_value=True)
    def test_playback_uses_same_route(self, reuse, shell):
        url = "https://www.youtube.com/watch?v=abc123_X-yZ&autoplay=1"
        actions.open_chrome(url)
        reuse.assert_called_once_with(url)
        shell.assert_not_called()

    @patch("actions.chrome_path",return_value="chrome.exe")
    @patch("actions.os.startfile")
    @patch("actions.subprocess.run")
    def test_no_tab_or_timeout(self, run, shell, path):
        run.return_value.returncode = 1
        for error in (None, subprocess.TimeoutExpired("powershell",6)):
            run.side_effect = error
            actions.launch("youtube c++ lessons")
            shell.assert_called_once_with("chrome.exe","open",
                arguments='"https://www.youtube.com/results?search_query=c%2B%2B+lessons"')
            shell.reset_mock()
