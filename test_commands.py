import unittest
from unittest.mock import Mock, patch
import bablu as app
from companion import REACTIONS


class Commands(unittest.TestCase):
    def setUp(self):
        for name in ("pet","root","log","show","agenda","worker","hide"):
            mock = patch.object(app,name,create=True)
            mock.start()
            self.addCleanup(mock.stop)
        app.paste_timer = app.review_box = None
        app.busy = False

    @patch("actions.launch")
    def test_apps(self, launch):
        for name, reaction in {"YouTube":"video","Google":"browse","GitHub":"coding",
                               "Gmail":"mail","Calculator":"math","Notepad":"typing"}.items():
            app.command("Open "+name)
            launch.assert_called_with(name.lower())
            app.pet.react.assert_called_with(reaction,2.8)
            self.assertIn(reaction,REACTIONS)

    def test_clock(self):
        app.command("Remind me at 3 PM to study")
        app.agenda.add.assert_called_once()
        app.pet.react.assert_called_with("clock",3)

    def test_tasks(self):
        for text, expected in [("math 4+5","math"),("code a loop","coding"),("chat explain gravity","chat")]:
            app.busy = False
            app.command(text)
            self.assertEqual(app.busy,expected)
        app.busy = False
        app.dispatch("capture","read screen")
        self.assertEqual(app.busy,"scan")
        app.dispatch("failed","offline")
        app.pet.react.assert_called_with("error",2.1)

    def test_countdown(self):
        app.paste("hello")
        app.command("cancel")
        app.root.after_cancel.assert_called_once()
        app.worker.assert_not_called()
        app.pet.react.assert_called_with("cancelled",1.5)

    @patch("actions.apply")
    @patch("bablu.review")
    def test_save_after_review(self, review, apply):
        app.dispatch("patch",("a.py",b"a",b"b","diff"))
        apply.assert_not_called()
        review.call_args.args[2]()
        apply.assert_called_once()
        app.pet.react.assert_called_with("done",2.5)

    def test_name(self):
        for text in ("whats your name","What's your name?","who are you","hello"):
            app.command(text)
            self.assertIn("Bablu",app.log.call_args.args[0])
            self.assertTrue(app.log.call_args.args[1])
        app.worker.assert_not_called()

    @patch("brain.request",side_effect=ConnectionRefusedError)
    @patch("local_chat.reply",return_value="New Delhi")
    def test_no_ollama(self,reply,request):
        self.assertEqual(app.brain.plan("Capital of India?"),("reply","New Delhi"))
        reply.assert_called_once_with("Capital of India?")

    @patch("actions.chrome_path",return_value="chrome.exe")
    @patch("actions.subprocess.Popen")
    @patch("actions.os.startfile")
    def test_chrome(self, shell, start, path):
        for name in ("Chrome","Google Chrome","browser"):
            app.command("Open "+name)
            shell.assert_called_with("chrome.exe","open",arguments='"chrome://newtab/"')
        start.assert_not_called()
        shell.side_effect = OSError("Shell unavailable")
        start.return_value.wait.return_value = 0
        for name in ("Chrome","Google Chrome","browser"):
            app.command("Open "+name)
            start.assert_called_with(["chrome.exe","chrome://newtab/"])
        start.return_value.wait.return_value = 1
        app.command("Open Chrome")
        self.assertIn("could not start",app.log.call_args.args[0])
        path.return_value = None
        app.command("Open Chrome")
        self.assertIn("could not start",app.log.call_args.args[0])

    @patch("actions.launch")
    def test_natural_commands(self, launch):
        for text in ("please open Chrome", "can you launch Chrome", "Open chrome for me",
                     "Start Chrome", "open a browser"):
            app.command(text)
            self.assertIn(launch.call_args.args[0], ("chrome","browser"))
        app.command("Open Chrome and search for Python tutorials")
        launch.assert_called_with("chrome search python tutorials")

    @patch("actions.chrome_path",return_value="chrome.exe")
    @patch("actions.subprocess.Popen")
    @patch("actions.os.startfile")
    def test_youtube_after_chrome(self,shell,start,path):
        app.command("Open Chrome")
        app.command("Open YouTube")
        self.assertEqual([c.kwargs["arguments"] for c in shell.call_args_list],
                         ['"chrome://newtab/"', '"https://www.youtube.com/"'])
        start.assert_not_called()
        shell.side_effect = OSError
        start.return_value.wait.return_value = 0
        app.command("Open YouTube")
        start.assert_called_once_with(["chrome.exe","https://www.youtube.com/"])

    @patch("actions.chrome_path",return_value="chrome.exe")
    @patch("actions.os.startfile")
    def test_chrome_search(self,shell,path):
        app.actions.launch("chrome search c++ tutorials")
        shell.assert_called_once_with("chrome.exe","open",
            arguments='"https://www.google.com/search?q=c%2B%2B+tutorials"')

    @patch("actions.os.startfile")
    @patch("actions.chrome_path",return_value="chrome.exe")
    @patch("actions.reuse_youtube_tab",return_value=False)
    def test_chrome_only(self,reuse,path,shell):
        for name in ("youtube","github","gmail","google","google dogs","youtube music"):
            app.actions.launch(name)
            self.assertEqual(shell.call_args.args[0],"chrome.exe")
            self.assertTrue(shell.call_args.kwargs["arguments"].startswith('"https://'))
        for name in ("edge","microsoft edge","msedge.exe"):
            with self.assertRaises(ValueError):
                app.actions.launch(name)
        self.assertEqual(shell.call_count,6)

    @patch("actions.launch")
    def test_browser_replies(self,launch):
        app.command("Open Microsoft Edge")
        launch.assert_not_called()
        app.command("Open YouTube in Chrome")
        launch.assert_called_once_with("youtube")
        app.log.assert_called_with("Opening YouTube in Chrome.",True)
        app.command("What day is it")
        app.pet.react.assert_called_with("clock",2)

    def test_everyday_requests(self):
        for words, action in [
            ("I need to check my emails",("open","gmail")),
            ("I want to take notes",("open","notepad")),
            ("Can you find videos on Java inheritance?",("youtube","java inheritance")),
            ("Look up the weather in Bengaluru",("google","the weather in bengaluru"))]:
            self.assertEqual(app.brain.plan(words),action)

    @patch("brain.ask",side_effect=ConnectionError)
    @patch("local_chat.snapshot",return_value=True)
    @patch("local_chat.interpret")
    def test_local_proposals(self,model,cache,ask):
        model.return_value='{"action":"open","value":"gmail"}'
        self.assertEqual(app.brain.plan("I want my inbox"),("open","gmail"))
        model.return_value='{"action":"open","value":"cmd.exe"}'
        self.assertEqual(app.brain.plan("I want my inbox")[0],"reply")
