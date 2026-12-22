import sys
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import restart_tray as tray


class RestartTests(unittest.TestCase):
    def test_windows_click_and_cleanup(self):
        root = tk.Tk()
        root.withdraw()
        request = Mock()
        send = tray.api("user32", "SendMessageW", tray.ct.c_ssize_t, tray.w.HWND,
                        tray.w.UINT, tray.w.WPARAM, tray.w.LPARAM)
        with patch.object(tray, "notify", side_effect=[False, True, True, True]) as notify:
            try:
                icon = tray.RestartIcon(root, request)
                self.assertTrue(icon.data.icon)
                self.assertFalse(icon.visible)
                icon.add()
                self.assertTrue(icon.visible)
                send(icon.data.window, icon.created, 0, 0)
                send(icon.data.window, tray.CALLBACK, 1, 0x0200)
                request.assert_not_called()
                send(icon.data.window, tray.CALLBACK, 1, tray.LEFT_UP)
                request.assert_called_once_with()
            finally:
                root.destroy()
            self.assertIsNone(icon.data.icon)
            self.assertEqual([call.args[0] for call in notify.call_args_list],
                             [tray.ADD, tray.ADD, tray.ADD, tray.DELETE])

    @patch("restart_tray.subprocess.Popen")
    def test_relaunch_uses_same_environment_and_shows_pet(self, launch):
        script = Path("bablu.py").resolve()
        for args, flags in [([], []), (["--hidden"], ["--standby"]),
                            (["--standby", "--smoke"], ["--standby"])]:
            tray.relaunch(script, args)
            exe, *rest = launch.call_args.args[0]
            self.assertEqual(Path(exe).parent, Path(sys.executable).parent)
            self.assertEqual(rest, [str(script), *flags])
