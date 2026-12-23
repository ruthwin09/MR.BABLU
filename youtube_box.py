"""Hold the verified YouTube controls while Scout flies to the search box."""
import json
import os
from pathlib import Path
import subprocess
import threading

import actions
import desktop_focus


class SearchBox:
    def __init__(self, topic):
        self.topic = topic
        self.endpoint = None
        self.process = None
        self.timer = None
        self.cancelled = threading.Event()

    def close(self):
        self.cancelled.set()
        if self.timer:
            self.timer.cancel()
        if self.process and self.process.poll() is None:
            self.process.kill()

    def locate(self):
        """Return the session and field to the UI, keeping UI Automation off Tk."""
        try:
            script = Path(__file__).with_name("youtube_tab.ps1").read_text(encoding="utf8")
            for attempt in range(3):
                if self.cancelled.is_set():
                    break
                proc = self.process = subprocess.Popen(
                    ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
                    env={**os.environ, "BABLU_SEARCH_TEXT": self.topic, "BABLU_YOUTUBE_URL": ""},
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                    text=True, creationflags=subprocess.CREATE_NO_WINDOW)
                self.timer = threading.Timer(35, proc.kill)
                self.timer.daemon = True
                self.timer.start()
                line = proc.stdout.readline()
                if line:
                    window, x, y, w, h = json.loads(line)
                    info = desktop_focus.gui_info(window)
                    field = desktop_focus.Target(window, info.hwndFocus,
                        (round(x+10), round(y+h/2)), bounds=(x,y,w,h))
                    return self, field
                code = proc.wait(timeout=1)
                self.timer.cancel()
                if code != 10 or self.cancelled.is_set():
                    break
                if attempt == 0:
                    actions.open_chrome(actions.SITES["youtube"])
                self.cancelled.wait(1)
        except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired):
            pass
        self.close()
        return self, None

    def submit(self, cancelled, follow):
        proc = self.process
        try:
            count = 0
            while not self.cancelled.is_set() and not cancelled.is_set():
                proc.stdin.write("next\n")
                proc.stdin.flush()
                reply = proc.stdout.readline().strip()
                if reply == "done":
                    return
                self.endpoint = None
                if reply.startswith("typed "):
                    x,y = json.loads(reply[6:])
                    self.endpoint = round(x),round(y)
                elif reply != "typed":
                    break
                count += 1
                follow(count)
                cancelled.wait(.065)
        except OSError:
            pass
        finally:
            self.close()
        raise ValueError("YouTube search stopped. Check the active tab or try again.")

