import re
import sqlite3
from datetime import datetime, timedelta


def parse(command, now=None):
    now = now or datetime.now()
    s = command.strip().lower().rstrip(".!?")
    if not s.startswith("remind me"):
        return
    match = re.fullmatch(r"remind me in (\d+) (seconds?|minutes?|hours?) to (.+)", s)
    if match:
        count, unit, task = match.groups()
        return now + timedelta(**{unit.rstrip("s")+"s": int(count)}), task
    match = re.fullmatch(r"remind me (tomorrow )?at (\d{1,2})(?:[:.](\d\d))?\s*([ap]\.?m\.?)?( tomorrow)? to (.+)", s)
    if not match:
        raise ValueError("Try 'remind me at 3:00 PM to study' or 'remind me in 10 minutes to call'.")
    day, h, m, suffix, later, task = match.groups()
    h = int(h)
    if suffix and not 1 <= h <= 12:
        raise ValueError("Use hours 1 through 12 with AM or PM.")
    hours = [h % 12 + 12 * suffix.startswith("p")] if suffix else (
        [h % 12, h % 12 + 12] if 1 <= h <= 12 else [h])
    times = [now.replace(hour=x, minute=int(m or 0), second=0, microsecond=0) for x in hours]
    if day or later:
        return min(times) + timedelta(days=1), task
    return min(t if t > now else t + timedelta(days=1) for t in times), task


class Agenda:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute("CREATE TABLE IF NOT EXISTS tasks (due REAL, task TEXT)")

    def add(self, when, task):
        with self.db:
            self.db.execute("INSERT INTO tasks VALUES (?,?)", (when.timestamp(), task))

    def pending(self):
        return self.db.execute("SELECT rowid,due,task FROM tasks ORDER BY due").fetchall()

    def dismiss(self, key):
        with self.db:
            self.db.execute("DELETE FROM tasks WHERE rowid=?", (key,))
