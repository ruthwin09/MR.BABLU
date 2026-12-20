import unittest
from unittest.mock import patch
from PIL import Image
import visual


class VisualTests(unittest.TestCase):
    def test_points(self):
        self.assertEqual(visual.parse("[0.5,1]", "showui","click",(101,51)),[(50,50)])
        self.assertEqual(visual.parse("drag(start_box='(100,200)', end_box='(900,800)')",
                                    "tars","drag",(101,51)),[(10,10),(90,40)])
        self.assertEqual(visual.parse("[[0,0],[1,1]]","showui","drag",(101,51)),[(0,0),(100,50)])

    def test_reject(self):
        for raw in ("[true,0]","[1.1,0]","[0,NaN]","[0,0,0]","null"):
            with self.assertRaises(ValueError):
                visual.parse(raw,"showui","click",(100,100))
        with self.assertRaises(ValueError):
            visual.parse("click(start_box='(1,2)'); quit()","tars","click",(100,100))

    @patch("visual.request")
    def test_protocol(self,request):
        request.side_effect=[{"data":[{"id":"showui-2b"}]},
                             {"choices":[{"message":{"content":"[1,1]"}}]}]
        self.assertEqual(visual.infer("showui","click","Save",Image.new("RGB",(1920,1080))),[(1919,1079)])
        self.assertEqual(request.call_count,2)
