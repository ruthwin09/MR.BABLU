import threading
import unittest
from unittest.mock import Mock, patch

import bablu
import handsfree
import voice


class ContinuousConversationTests(unittest.TestCase):
    def test_three_commands_one_wake_and_explicit_pause(self):
        armed = threading.Event()
        panel = Mock(options={"continuous": True, "speak": False, "beep": False, "delay": 18})
        with patch.multiple(bablu, create=True, armed=armed, voice_only=True, panel=panel,
                            pet=Mock(), root=Mock(), status=Mock(), show=Mock(), log=Mock(),
                            mic=threading.Event(), approval=handsfree.Approval()):
            handsfree.receive("hey bablu what is your name", armed, bablu.dispatch)
            bablu.log.assert_called_with("My name is Bablu. I'm your desktop assistant.", True)
            self.assertTrue(armed.is_set())
            handsfree.receive("what time is it", armed, bablu.dispatch)
            self.assertTrue(armed.is_set())
            handsfree.receive("what can you do", armed, bablu.dispatch)
            self.assertIn("open apps", bablu.log.call_args.args[0])
            self.assertTrue(armed.is_set())
            handsfree.receive("stop listening", armed, bablu.dispatch)
            self.assertFalse(armed.is_set())
            count = bablu.log.call_count
            handsfree.receive("what time is it", armed, bablu.dispatch)
            self.assertEqual(bablu.log.call_count, count)

    def test_single_command_mode_still_available(self):
        armed = threading.Event()
        panel = Mock(options={"continuous": False, "speak": False, "beep": False, "delay": 18})
        with patch.multiple(bablu, create=True, armed=armed, voice_only=True, panel=panel,
                            pet=Mock(), root=Mock(), status=Mock(), show=Mock(), log=Mock(),
                            mic=threading.Event(), approval=handsfree.Approval()):
            handsfree.receive("hey bablu what is your name", armed, bablu.dispatch)
            self.assertFalse(armed.is_set())

    def test_wake_variants(self):
        for phrase in ("hey bablu", "hey bob loo", "hey bub lu", "hi babloo"):
            self.assertIsNotNone(voice.wake(phrase))
