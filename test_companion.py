import json
import unittest
from pathlib import Path
from unittest.mock import patch
from companion import Companion


class PetTests(unittest.TestCase):
    def setUp(self):
        self.pet = Companion.__new__(Companion)
        self.pet.native = True
        self.pet.state = "idle"
        self.pet.react("idle")

    def test_priority(self):
        p = self.pet
        p.react("sleeping")
        for listening, speaking, busy, expected in [
            (True,True,"working","speaking"),
            (True,False,"thinking","listening"),
            (False,False,"working","working"),
            (False,False,"thinking","thinking"),
            (False,False,False,"sleeping")
        ]:
            p.tick(listening,speaking,busy)
            self.assertEqual(p.state,expected)

    def test_expiry(self):
        with patch("companion.time.monotonic",side_effect=[0,1,3]):
            self.pet.react("happy",2)
            self.pet.tick(False,False,False)
            self.assertEqual(self.pet.state,"happy")
            self.pet.tick(False,False,False)
            self.assertEqual(self.pet.state,"idle")

    def test_clips(self):
        clips = json.loads(Path("motion.js").read_text().split("=",1)[1].strip().rstrip(";"))
        self.assertEqual(set(clips),set("idle sleeping listening speaking happy thinking working scout_outbound scout_working scout_returning".split()))
        for duration, frames in clips.values():
            self.assertGreater(duration,0)
            self.assertEqual(len(frames),61)
            self.assertTrue(all(len(frame)==5 for frame in frames))
        for name in ("scout_outbound","scout_working","scout_returning"):
            frames=clips[name][1]
            self.assertEqual(frames[0],frames[-1])
            self.assertGreater(len({tuple(frame) for frame in frames}),10)

    def test_continuous_reaction(self):
        self.pet.react("done",2)
        self.pet.tick(True,False,False)
        self.assertEqual(self.pet.state,"done")
        self.pet.tick(True,True,False)
        self.assertEqual(self.pet.state,"speaking")
        self.pet.tick(False,False,"scout_working")
        self.assertEqual(self.pet.state,"scout_working")

    def test_piloting_until_docked(self):
        for phase in ("scout_outbound", "scout_working", "scout_returning"):
            self.pet.tick(True, True, phase)
            self.assertEqual(self.pet.state, phase)
        self.pet.tick(False, False, False)
        self.assertEqual(self.pet.state, "idle")

    def test_pilot_art_and_paw_motion(self):
        from companion import Native
        from types import SimpleNamespace
        import pymupdf
        with patch("companion.tk"), patch("pymupdf.open", wraps=pymupdf.open) as render:
            native = Native(None, SimpleNamespace(right=800,bottom=600), None, self.pet)
            for phase in ("scout_outbound","scout_working","scout_returning","idle"):
                self.pet.tick(False, False, phase if phase!="idle" else False)
                native.draw()
                svg = render.call_args.kwargs["stream"].decode()
                for element in ("pc","leftPaw","rightPaw","signal"):
                    self.assertEqual(f'id="{element}"' in svg,phase!="idle")
                if phase!="idle":
                    self.assertIn('id="leftPaw" transform=',svg)
                    self.assertNotIn('id="bar"',svg)
