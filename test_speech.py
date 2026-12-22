import os
import threading
import unittest
from unittest.mock import Mock, MagicMock, patch
from types import SimpleNamespace
import numpy as np
import handsfree
import voice


class SpeechTests(unittest.TestCase):
    def test_commands(self):
        for words,expected in [
            ("Could you please launch Google Chrome browser?", "open chrome"),
            ("Search on You Tube guitar lessons", "search youtube for guitar lessons"),
            ("Search for Python on Google", "search google for python"),
            ("Tell me the time", "what time is it"),
            ("Open Git Hub", "open github")]:
            self.assertEqual(handsfree.normalize_command(words),expected)

    def test_first_and_followup(self):
        model = Mock()
        model.transcribe.side_effect = [[SimpleNamespace(text=t)] for t in
            ("Hey Bablu, open Chrome.", "What time is it?")]
        stop,armed = threading.Event(),threading.Event()
        driver = MagicMock()
        mic = driver.InputStream.return_value.__enter__.return_value
        blocks = iter(([1]+[0]*7)+([1]+[0]*9))
        mic.read.side_effect = lambda n:(np.full((n,1),next(blocks),dtype=np.float32),False)
        events=[]
        def send(key,value):
            events.append((key,value))
            if key=="command" and value.startswith("What"):
                stop.set()
        with patch.dict("sys.modules",sounddevice=driver), patch.dict(os.environ,BABLU_ASR="0.6B"), patch.object(voice,"load_qwen",return_value=model) as load:
            voice.listen(send,stop,armed)
        load.assert_called_once_with("0.6B")
        self.assertEqual(events,[("status","Loading Qwen3-ASR-0.6B"),("status","Qwen3-ASR-0.6B ready"),
            ("wake",""),("command","open Chrome."),("command","What time is it?")])
        self.assertEqual(model.transcribe.call_args.kwargs["audio"][1],16000)


    @patch.dict(os.environ, BABLU_RMS="")
    def test_soft_speech_and_noise(self):
        gate = voice.SpeechGate()
        for _ in range(30):
            self.assertFalse(gate.voiced(.001,False))
        self.assertTrue(gate.voiced(.007,False))
        self.assertTrue(gate.voiced(.003,True))
        self.assertFalse(gate.voiced(.001,True))

    @patch.dict(os.environ, BABLU_RMS="0.02")
    def test_manual_threshold(self):
        gate=voice.SpeechGate()
        self.assertFalse(gate.voiced(.015,False))
        self.assertTrue(gate.voiced(.025,False))
