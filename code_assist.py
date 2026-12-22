"""Saved-file diagnostics. Never execute the user's source."""
import ast
import ctypes
import os
from pathlib import Path
import re
import subprocess

EXTENSIONS = {".py",".js",".mjs",".cjs"}
selected = None


def intent(text):
    if re.match(r"^(?:type|search (?:google|youtube|chrome) for|open) ",text):
        return None
    if re.match(r"^(?:what is|how to|how do|explain|why|don't|do not|never)\b",text):
        return None
    if not re.search(r"\b(?:code|errors?|bugs?|file|syntax|debug)\b",text):
        return None
    if re.search(r"\b(?:don't|do not|without|never|explain|how to|how do|why|what is)\b",text):
        return "check"
    if re.search(r"\b(?:fix|repair|correct|debug)\b",text):
        return "repair"
    if re.search(r"\b(?:search|find|check|scan|inspect|review|analyze|analyse)\b",text):
        return "check"


def active_file(hwnd):
    if not hwnd:
        return None
    title = ctypes.create_unicode_buffer(2048)
    ctypes.windll.user32.GetWindowTextW(ctypes.c_void_p(hwnd),title,len(title))
    name = title.value.strip()
    if not name or name.startswith(("*","●")):
        return None
    configured = os.getenv("BABLU_SOURCE")
    candidate = selected or (Path(configured) if configured else None)
    if candidate and candidate.is_absolute() and (name.casefold()==str(candidate).casefold() or name.casefold().startswith(str(candidate).casefold()+" - ")):
        return candidate
    return None


def syntax(path,text):
    if path.suffix == ".py":
        try:
            compile(text,str(path),"exec",dont_inherit=True)
        except SyntaxError as exc:
            return f"Line {exc.lineno}: {exc.msg}"
        return ""
    if path.suffix not in EXTENSIONS:
        raise ValueError("Choose a Python or JavaScript file.")
    args=["node","--check"]
    if path.suffix==".mjs":
        args.append("--input-type=module")
    proc=subprocess.run(args,input=text.encode(),capture_output=True,timeout=8,
                        creationflags=0x08000000,env={k:v for k,v in os.environ.items()
                        if k.upper() not in ("NODE_OPTIONS","NODE_PATH")})
    return proc.stderr.decode(errors="replace")[:500] or "Invalid JavaScript" if proc.returncode else ""


def source(path):
    if path.is_symlink() or not path.is_file() or path.suffix not in EXTENSIONS or path.stat().st_size>9000:
        raise ValueError("Choose a saved Python or JavaScript file under 9 KB.")
    raw=path.read_bytes()
    return raw,raw.decode("utf-8-sig")


def check(path):
    _,text=source(path)
    error=syntax(path,text)
    return path.name+": "+(error or "Syntax passed. Runtime and logic errors require tests.")


def minimal(path,text):
    if path.suffix!=".py":
        return None
    try:
        ast.parse(text)
    except SyntaxError as exc:
        lines=text.splitlines(keepends=True)
        if not exc.lineno or exc.lineno>len(lines):
            return None
        i=exc.lineno-1
        line=lines[i].rstrip()
        if "#" in line or line.endswith("\\"):
            return None
        if exc.msg=="expected ':'":
            end=":"
        elif exc.msg=="'(' was never closed" and i==len(lines)-1 and line.count("(")==line.count(")")+1:
            end=")"
        else:
            return None
        lines[i]=line+end+lines[i][len(line):]
        candidate="".join(lines)
        if not syntax(path,candidate):
            return candidate
    return None


def repair(path,problem):
    import actions
    raw,text=source(path)
    fixed=minimal(path,text)
    if fixed:
        updated=(raw[:3] if raw.startswith(b"\xef\xbb\xbf") else b"")+fixed.encode()
        backup=actions.apply(path,raw,updated)
        return ("saved",f"Fixed {path.name}. Syntax passed. Backup: {backup.name}")
    return ("review",actions.repair(path,problem))
