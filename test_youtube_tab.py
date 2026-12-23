import unittest
from unittest.mock import patch
import subprocess
import actions
import bablu


class TabTests(unittest.TestCase):
    @patch("actions.os.startfile")
    @patch("actions.subprocess.run")
    def test_search_in_existing_tab(self, run, shell):
        run.return_value.returncode = 0
        with patch("bablu.pet", create=True), patch("bablu.show"), patch("bablu.log"), patch("bablu.scout",None):
            bablu.command("Search Raj Shamani in YouTube")
        run.assert_called_once()
        self.assertEqual(run.call_args.kwargs["env"]["BABLU_YOUTUBE_URL"],
                         "https://www.youtube.com/results?search_query=raj+shamani")
        self.assertNotIn("raj+shamani", str(run.call_args.args))
        shell.assert_not_called()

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
