import threading
import tkinter as tk
import unittest
from unittest.mock import Mock, patch

import bablu
import restart_tray as tray


class HomeTests(unittest.TestCase):
    def test_home_starts_stops_and_resumes(self):
        panel = Mock(options={"mic": False, "delay": 18, "beep": False},
                     vars={"mic": Mock()})

        def save(key, value):
            panel.options[key] = value
            bablu.setting(key, value)

        panel.save.side_effect = save
        with patch.multiple(bablu, create=True, panel=panel, mic=None, status=Mock(),
                            voice_only=True, pet=Mock(), show=Mock(), fallback=False,
                            deadline=0, armed=threading.Event(), start_listener=Mock()):
            bablu.handle("home", None)
            first = bablu.mic
            self.assertTrue(bablu.armed.is_set())
            self.assertFalse(first.is_set())
            panel.vars["mic"].set.assert_called_once_with(True)
            panel.save.assert_called_once_with("mic", True)

            bablu.handle("home", None)
            self.assertTrue(first.is_set())
            self.assertFalse(bablu.armed.is_set())
            panel.vars["mic"].set.assert_called_with(False)
            panel.save.assert_called_with("mic", False)
            bablu.handle("listener", (first, "wake", ""))
            self.assertFalse(bablu.armed.is_set())

            bablu.handle("home", None)
            self.assertTrue(bablu.armed.is_set())
            self.assertFalse(bablu.mic.is_set())
            self.assertEqual(bablu.start_listener.call_count, 2)
            self.assertEqual(bablu.show.call_count, 2)

            # Wake-word standby already has a running listener.
            bablu.armed.clear()
            bablu.handle("home", None)
            self.assertTrue(bablu.armed.is_set())
            self.assertEqual(bablu.start_listener.call_count, 2)

    @patch.object(tray, "notify", return_value=True)
    @patch.object(tray, "unbind_key")
    @patch.object(tray, "bind_key")
    def test_native_hotkey_and_conflict(self, bind, unbind, notify):
        send = tray.api("user32", "SendMessageW", tray.ct.c_ssize_t, tray.w.HWND,
                        tray.w.UINT, tray.w.WPARAM, tray.w.LPARAM)
        for success in (False, True):
            bind.return_value = success
            home = Mock()
            root = tk.Tk()
            root.withdraw()
            try:
                icon = tray.RestartIcon(root, Mock(), home)
                hwnd = icon.data.window
                bind.assert_called_with(hwnd, tray.HOME_ID, 0x4000, 0x24)
                send(hwnd, tray.WM_HOTKEY, tray.HOME_ID, 0x24 << 16)
                self.assertEqual(home.call_count, int(success))
            finally:
                root.destroy()
            self.assertEqual(unbind.call_count, int(success))

    @patch.object(tray, "key_state")
    def test_fallback_ignores_holds_and_modified_presses(self, state):
        icon = tray.RestartIcon.__new__(tray.RestartIcon)
        icon.root = Mock()
        home = Mock()
        down = False
        for keys in ([36, 17], [36], [], [36, 16], [], [36], [36], [], [36]):
            state.side_effect = lambda k: 0x8000 if k in keys else 0
            icon.poll_home(home, down)
            down = icon.root.after.call_args.args[-1]
        self.assertEqual(home.call_count, 2)
