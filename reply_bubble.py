"""A small, non-blocking text reply above the desktop companion."""
import tkinter as tk
from tkinter import font
from overlay import nonactivating


class ReplyBubble:
    WIDTH = 302
    PADDING = 12
    MAX_LINES = 7

    def __init__(self, root, rect, open_history):
        self.root, self.rect, self.open_history = root, rect, open_history
        self.win = self.label = self.timer = None
        self.message = ""

    def _build(self):
        self.win = tk.Toplevel(self.root)
        self.win.withdraw()
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.configure(bg="#383838", padx=1, pady=1, takefocus=False)
        self.label = tk.Label(
            self.win, bg="#101010", fg="#ffffff", justify="left",
            anchor="w", font=("Segoe UI", -14), padx=self.PADDING,
            pady=10, cursor="hand2", takefocus=False,
        )
        self.label.pack(fill="both", expand=True)
        self.label.bind("<Button-1>", self._open)
        self.label.bind("<Button-3>", lambda _: self.hide())
        nonactivating(self.win)

    def preview(self, text):
        """Fit text to the bubble without silently losing the full history."""
        measure = font.Font(root=self.root, font=self.label.cget("font")).measure
        limit = self.WIDTH - 2 * (self.PADDING + 2)
        lines = []
        for paragraph in text.splitlines():
            line = ""
            for word in paragraph.split():
                for part in self._chunks(word, measure, limit):
                    trial = f"{line} {part}" if line else part
                    if measure(trial) > limit and line:
                        lines.append(line)
                        line = part
                    else:
                        line = trial
            lines.append(line)
            if len(lines) > self.MAX_LINES:
                break
        if len(lines) > self.MAX_LINES:
            lines = lines[: self.MAX_LINES - 1] + ["…  Click to read full reply"]
        return "\n".join(lines)

    @staticmethod
    def _chunks(word, measure, limit):
        while measure(word) > limit:
            i = 1
            while i < len(word) and measure(word[:i + 1]) <= limit:
                i += 1
            yield word[:i]
            word = word[i:]
        if word:
            yield word

    def show(self, text):
        text = str(text).strip()
        if not text:
            return
        if self.win is None:
            self._build()
        self.message = text
        self.label.configure(text=self.preview(text))
        self.win.update_idletasks()
        height = self.label.winfo_reqheight() + 2
        left = max(getattr(self.rect, "left", 0), self.rect.right - self.WIDTH - 12)
        top = max(getattr(self.rect, "top", 0), self.rect.bottom - 108 - 12 - height)
        self.win.geometry(f"{self.WIDTH}x{height}+{left}+{top}")
        self.win.deiconify()
        nonactivating(self.win)
        if self.timer is not None:
            self.root.after_cancel(self.timer)
        seconds = max(8, min(35, 4 + len(text.split()) / 3))
        self.timer = self.root.after(int(seconds * 1000), self.hide)

    def _open(self, _event):
        self.hide()
        self.open_history()

    def hide(self):
        if self.timer is not None:
            self.root.after_cancel(self.timer)
            self.timer = None
        if self.win is not None:
            self.win.withdraw()
