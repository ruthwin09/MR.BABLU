import os
import threading
import unittest
from unittest.mock import Mock, MagicMock, patch

import bablu
import voice


class StopSpeechTests(unittest.TestCase):
    def tearDown(self):
        voice.speaking.clear()

    @patch.dict(os.environ, BABLU_TTS="windows")
    def test_double_tap_stops_current_and_pending_but_not_future_replies(self):
        root, panel = Mock(), Mock()
        root.after.return_value = "pending"
        armed = threading.Event()
        armed.set()
        ticket = voice.speech_ticket()
        with patch.multiple(bablu, create=True, root=root, panel=panel,
                            panel_timer=None, armed=armed), patch.object(voice, "last_spoken", 0):
            voice.speaking.set()
            bablu.dispatch("pet", "panel")
            panel.open.assert_not_called()
            bablu.dispatch("pet", "silence")
            root.after_cancel.assert_called_once_with("pending")
            panel.open.assert_not_called()
            self.assertTrue(ticket.is_set())
            self.assertFalse(voice.speaking.is_set())
            self.assertTrue(armed.is_set())
            with patch("voice._synthesize") as play:
                play.return_value.returncode = 0
                voice.speak("already queued", ticket)
                play.assert_not_called()
                voice.speak("next command")
                play.assert_called_once()

    def test_single_click_still_opens_panel(self):
        root, panel = Mock(), Mock()
        with patch.multiple(bablu,create=True,root=root,panel=panel,panel_timer=None):
            voice.speaking.set()
            bablu.pet_tap("panel")
            root.after.call_args.args[1]()
            panel.open.assert_called_once()
            self.assertTrue(voice.speaking.is_set())

    def test_cancel_kills_only_owned_speech_process(self):
        process = MagicMock()
        process.poll.return_value = None
        cancel = Mock()
        cancel.is_set.return_value = False
        cancel.wait.return_value = True
        with patch("voice.subprocess.Popen") as launch:
            launch.return_value.__enter__.return_value = process
            self.assertIsNone(voice._synthesize(["test"],cancel))
            process.kill.assert_called_once()

    def test_piper_playback_stops_on_cancel(self):
        cancel = threading.Event()
        with patch("wave.open") as wav, patch("winsound.PlaySound") as play:
            wav.return_value.__enter__.return_value.getnframes.return_value = 220500
            wav.return_value.__enter__.return_value.getframerate.return_value = 22050
            play.side_effect = lambda *args: cancel.set()
            voice._play_file("test.wav",cancel)
            play.assert_called_with(None,0)

    def test_kokoro_does_not_play_next_chunk(self):
        sd = MagicMock()
        sd.get_stream.return_value.active = True
        pipeline = Mock(return_value=[(None,None,Mock()),(None,None,Mock())])
        sd.play.side_effect = lambda *a,**kw: voice.stop_speech()
        with patch.dict(os.environ,BABLU_TTS="kokoro"), patch.object(voice,"pipeline",pipeline), \
             patch.object(voice,"last_spoken",0), patch.dict("sys.modules",sounddevice=sd,kokoro=MagicMock()):
            voice.speak("test")
        sd.play.assert_called_once()
        sd.stop.assert_called_once()
