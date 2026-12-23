import threading
import time
import tkinter as tk
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from scout import Scout, flight_point, flight_duration, WIDTH, HEIGHT


class FlightTests(unittest.TestCase):
    def setUp(self):
        self.rect = SimpleNamespace(left=0,top=0,right=1000,bottom=700)

    def test_motion_has_exact_endpoints_and_arc(self):
        a,b=(900,620),(400,300)
        self.assertEqual(flight_point(a,b,0),a)
        self.assertEqual(flight_point(a,b,1),b)
        mid=flight_point(a,b,.5)
        self.assertAlmostEqual(mid[0],650)
        self.assertLess(mid[1],(a[1]+b[1])/2)
        self.assertLessEqual(flight_duration(a,b),1.6)

    def test_mission_executes_only_at_target_then_returns(self):
        root=Mock()
        scout=Scout(root,self.rect,enabled=False)
        performed=threading.Event()
        done,failed=Mock(),Mock()
        def work(_):
            performed.set()
            return "typed"
        destination=scout.near((320,400))
        self.assertTrue(scout.start(destination,work,done,failed))
        self.assertFalse(scout.start(destination,work,done,failed))
        self.assertFalse(performed.is_set())
        scout._advance(scout.started+scout.duration+.001)
        self.assertTrue(performed.wait(1))
        self.assertEqual(scout.position,destination)
        self.assertEqual(scout.state,"working")
        end=time.monotonic()+1
        while scout.state == "working" and time.monotonic()<end:
            scout._advance(scout.started+.5)
            time.sleep(.01)
        self.assertEqual(scout.state,"returning")
        done.assert_not_called()
        scout._advance(scout.started+scout.duration+.001)
        self.assertEqual(scout.state,"idle")
        self.assertFalse(scout.visible)
        self.assertEqual(scout.position,scout.dock())
        done.assert_called_once_with("typed")
        failed.assert_not_called()

    def test_cancel_during_outbound_never_executes(self):
        scout=Scout(Mock(),self.rect,enabled=False)
        work,done,failed=Mock(),Mock(),Mock()
        scout.start((100,100),work,done,failed)
        self.assertTrue(scout.cancel())
        scout._advance(scout.started+scout.duration+.001)
        work.assert_not_called()
        done.assert_not_called()
        self.assertIn("cancelled",failed.call_args.args[0])

    def test_actual_blender_frames_render_in_overlay(self):
        root=tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        scout=Scout(root,self.rect)
        self.addCleanup(scout.close)
        self.assertIsNone(scout.timer)
        scout.state="working"
        field=SimpleNamespace(window=1,focus=2,point=(200,300))
        scout.follow(field,0)
        with patch("desktop_focus.gui_info",return_value=SimpleNamespace(hwndFocus=2)), patch("desktop_focus.caret_point",side_effect=[(200,300),(240,300),(100,330)]):
            for point in [(200,300),(240,300),(100,330)]:
                scout._render(time.monotonic())
                self.assertEqual(scout.position,scout.near(point))
                self.assertFalse(scout.label.find_withtag("beam"))
                halo = scout.label.find_withtag("glow")
                self.assertGreater(len(halo),1)
                x,y,x2,y2 = scout.label.coords(halo[0])
                self.assertAlmostEqual((x+x2)/2,point[0]-round(scout.position[0]))
                self.assertAlmostEqual((y+y2)/2,point[1]-round(scout.position[1]))
        scout.state="returning"
        scout._render(time.monotonic())
        self.assertFalse(scout.label.find_withtag("beam"))
        self.assertFalse(scout.label.find_withtag("glow"))
        root.update()
        self.assertTrue(scout.win.winfo_viewable())
        self.assertEqual(len(scout.frames),8)
        self.assertEqual(scout.frames[0].width(),WIDTH)
        self.assertEqual(scout.frames[0].height(),HEIGHT)
        self.assertFalse(root.winfo_viewable())
        scout.conceal()
        root.update()
        self.assertFalse(scout.win.winfo_viewable())

    def test_estimate_stays_inside_field(self):
        scout=Scout(Mock(),self.rect)
        scout.state="working"
        scout.follow(SimpleNamespace(window=1,focus=2,point=(100,120),bounds=(90,100,80,40)),80)
        with patch("desktop_focus.gui_info",side_effect=RuntimeError):
            self.assertEqual(scout._target(),(162,120))

    @patch("desktop_focus.gui_info",return_value=SimpleNamespace(hwndFocus=2))
    @patch("desktop_focus.caret_point",return_value=(950,400))
    def test_browser_endpoint_and_stale_caret(self,caret,gui):
        scout=Scout(Mock(),self.rect)
        scout.state="working"
        field=SimpleNamespace(window=1,focus=2,point=(100,120),bounds=(90,100,80,40))
        scout.follow(field,0)
        self.assertEqual(scout._target(),(100,120))
        scout.follow(field,3,"WWW",(145,122))
        self.assertEqual(scout._target(),(145,122))
        gui.return_value.hwndFocus=3
        self.assertIsNone(scout._target())

    def test_dock_light_and_fade_at_both_ends(self):
        from scout import APPEAR, DISAPPEAR
        root = tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        scout = Scout(root,self.rect)
        self.addCleanup(scout.close)
        work,done,failed = Mock(),Mock(),Mock()
        scout.start((200,200),work,done,failed)
        def render(offset):
            now = scout.started+offset
            scout._advance(now)
            scout._render(now)
        render(APPEAR/2)
        self.assertEqual(scout.position,scout.dock())
        self.assertAlmostEqual(scout.win.attributes("-alpha"),.5,delta=.01)
        self.assertTrue(scout.label.find_withtag("dock"))
        work.assert_not_called()
        render(APPEAR+scout.flight/2)
        self.assertEqual(scout.win.attributes("-alpha"),1)
        self.assertFalse(scout.label.find_withtag("dock"))
        self.assertNotEqual(scout.position,scout.dock())
        scout.cancel()
        render(scout.flight+DISAPPEAR/2)
        self.assertEqual(scout.position,scout.dock())
        self.assertAlmostEqual(scout.win.attributes("-alpha"),.5,delta=.01)
        failed.assert_not_called()
        render(scout.duration+.001)
        self.assertEqual(scout.win.state(),"withdrawn")
        self.assertFalse(scout.active)
        failed.assert_called_once()
        self.assertTrue(scout.start((200,200),work,done,failed))
        render(0)
        self.assertEqual(scout.win.attributes("-alpha"),0)

    def test_cancel_during_appearance_reverses_without_flash(self):
        from scout import APPEAR
        scout = Scout(Mock(),self.rect)
        work,done,failed = Mock(),Mock(),Mock()
        scout.start((200,200),work,done,failed)
        scout._advance(scout.started+APPEAR/3)
        before = scout.presence
        scout.cancel()
        scout._advance(scout.started+scout.duration/2)
        self.assertAlmostEqual(scout.presence,before/2)
        scout._advance(scout.started+scout.duration+.01)
        work.assert_not_called()
        failed.assert_called_once()
        self.assertFalse(scout.active)
