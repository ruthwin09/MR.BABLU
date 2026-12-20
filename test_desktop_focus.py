import threading
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import bablu
import desktop_focus as focus


EDIT = {"kind":"ControlType.Edit","enabled":True,"focused":True,
        "password":False,"readonly":False,"box":[100,120,240,30],"id":[1,5,9]}


class FocusTests(unittest.TestCase):
    @patch.object(focus,"foreground",return_value=101)
    @patch.object(focus,"gui_info",return_value=SimpleNamespace(hwndFocus=202))
    @patch.object(focus,"caret_point",return_value=None)
    @patch.object(focus,"accessible_field",return_value=EDIT)
    def test_browser_edit_target_geometry(self,access,caret,gui,fg):
        field=focus.capture(101)
        self.assertEqual(field.window,101)
        self.assertEqual(field.focus,202)
        self.assertEqual(field.point,(125,135))
        self.assertTrue(field.matches(check_accessibility=True))
        access.return_value=dict(EDIT,id=[1,5,10])
        self.assertFalse(field.matches(check_accessibility=True))
        fg.return_value=102
        self.assertFalse(field.matches())

    @patch.object(focus,"foreground",return_value=101)
    @patch.object(focus,"gui_info",return_value=SimpleNamespace(hwndFocus=202))
    @patch.object(focus,"caret_point",return_value=(30,50))
    @patch.object(focus,"accessible_field",return_value=None)
    def test_native_caret_fallback_and_password_rejection(self,access,caret,gui,fg):
        self.assertEqual(focus.capture(101).point,(30,50))
        access.return_value=dict(EDIT,password=True)
        with self.assertRaisesRegex(RuntimeError,"protected"):
            focus.capture(101)
        access.return_value=None
        caret.return_value=None
        with self.assertRaisesRegex(RuntimeError,"editable field"):
            focus.capture(101)

    @patch.object(bablu.handsfree,"type_text")
    def test_typing_waits_for_flight_and_validates_target(self,write):
        field=Mock(window=101,point=(200,250))
        field.matches.return_value=True
        scout=Mock(active=False,enabled=True)
        scout.near.return_value=(160,174)
        with patch.multiple(bablu,create=True,scout=scout,pet=Mock(),log=Mock()):
            bablu.type_at("Hello world",field)
            write.assert_not_called()
            point,perform,done,failed=scout.start.call_args.args
            self.assertEqual(point,(160,174))
            perform(threading.Event())
            field.matches.assert_called_with(check_accessibility=True)
            write.assert_called_once()
            self.assertEqual(write.call_args.args,("Hello world",101))
            self.assertEqual(write.call_args.kwargs["pace"],.025)
            done(None)
            bablu.log.assert_called_with("Typing finished.",True)
            write.reset_mock()
            field.matches.return_value=False
            with self.assertRaisesRegex(ValueError,"No text was entered"):
                perform(threading.Event())
            write.assert_not_called()

    @patch.object(bablu.actions,"launch")
    def test_open_app_only_on_arrival(self,launch):
        scout=Mock(active=False,enabled=True)
        with patch.multiple(bablu,create=True,scout=scout,pet=Mock(),log=Mock()):
            bablu.launch_task("chrome","browse","Opening chrome")
            launch.assert_not_called()
            _,perform,done,failed=scout.start.call_args.args
            perform(threading.Event())
            launch.assert_called_once_with("chrome")
            done(None)
            bablu.log.assert_called_with("Opening chrome",True)
