import threading
import unittest
from unittest.mock import Mock, patch
import handsfree
import bablu


class VoiceTests(unittest.TestCase):
    def test_wake(self):
        armed = threading.Event()
        events = []
        send = lambda *pair: events.append(pair)
        handsfree.receive("open youtube",armed,send)
        self.assertFalse(events)
        handsfree.receive("hey bablu open youtube",armed,send)
        self.assertEqual(events,[("wake",""),("command","open youtube")])
        armed.set()
        handsfree.receive("remind me in ten seconds to drink water",armed,send)
        self.assertEqual(events[-1],("command","remind me in 10 seconds to drink water"))
        self.assertTrue(armed.is_set())
        handsfree.receive("what time is it",armed,send)
        self.assertEqual(events[-1],("command","what time is it"))
        self.assertEqual(sum(event=="wake" for event,_ in events),1)
        armed.clear()
        handsfree.receive("open chrome",armed,send)
        self.assertEqual(events[-1],("command","what time is it"))

    def test_one_shot(self):
        a = handsfree.Approval()
        fn = Mock()
        a.request(fn)
        a.resolve("cancel")
        a.resolve("confirm")
        fn.assert_not_called()
        a.request(fn)
        a.deadline = 0
        a.resolve("confirm")
        fn.assert_not_called()
        a.request(fn)
        a.resolve("Confirm.")
        a.resolve("confirm")
        fn.assert_called_once()

    @patch.object(bablu,"voice_only",True)
    @patch.object(bablu,"root",create=True)
    @patch.object(bablu,"pet",create=True)
    @patch.object(bablu,"worker")
    @patch.object(bablu.actions,"launch")
    def test_no_panel(self, launch, worker, pet, root):
        bablu.command("Open YouTube")
        launch.assert_called_once_with("youtube")
        root.deiconify.assert_not_called()
        with patch.object(bablu.messagebox,"askyesno") as dialog:
            bablu.command("read my screen")
            dialog.assert_not_called()
            bablu.command("cancel")
            self.assertIsNone(bablu.approval.action)

    def test_reconnect(self):
        armed = threading.Event()
        armed.set()
        stop = Mock()
        stop.is_set.return_value = False
        stop.wait.side_effect = [False, True]
        send = Mock()
        with patch.object(handsfree,"session") as run:
            handsfree.listen(send,stop,armed)
            self.assertEqual(run.call_count,2)
        self.assertTrue(armed.is_set())
        self.assertEqual([c.args[0] for c in stop.wait.call_args_list],[1,2])

