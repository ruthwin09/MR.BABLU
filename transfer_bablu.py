"""Move the Windows installation, preserving shared model and data paths."""
import hashlib
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import venv

SOURCE = Path(__file__).resolve().parent
DEST = Path("D:/BABLU-COPILOT")
MODELS = ("Qwen--Qwen3-ASR-0.6B", "Qwen--Qwen3-ASR-1.7B",
          "Qwen--Qwen2.5-0.5B-Instruct", "Qwen--Qwen2.5-1.5B-Instruct",
          "Systran--faster-whisper-small", "mobiuslabsgmbh--faster-whisper-large-v3-turbo")


def sources():
    yield SOURCE, DEST / "MR.BABLU"
    data = Path(os.environ["LOCALAPPDATA"]) / "MrBablu"
    if data.is_dir():
        yield data, DEST / "MrBablu-data"
    hub = Path(os.environ.get("HF_HUB_CACHE", Path.home()/".cache/huggingface/hub"))
    for name in MODELS:
        folder = hub / ("models--" + name)
        if folder.is_dir() and folder.drive.upper() == "C:":
            yield folder, DEST / "models" / folder.name


def inventory(root):
    result = {}
    pending = [root]
    while pending:
        with os.scandir(pending.pop()) as entries:
            for entry in entries:
                path = Path(entry.path)
                info = entry.stat(follow_symlinks=False)
                if entry.is_symlink() or getattr(info, "st_reparse_tag", 0) == stat.IO_REPARSE_TAG_MOUNT_POINT:
                    raise RuntimeError(f"Linked folder or file needs review: {path}")
                if entry.is_dir(follow_symlinks=False):
                    pending.append(path)
                elif stat.S_ISREG(info.st_mode):
                    result[path.relative_to(root)] = (info.st_size, info.st_mtime_ns)
    return result


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").digest()


def copy_verified(src, dst, manifest):
    print(f"Copying and verifying {src.name} ({len(manifest)} files)...", flush=True)
    shutil.copytree(src, dst, symlinks=True)
    for index, name in enumerate(manifest, 1):
        if index % 10000 == 0:
            print(f"Verifying {index}/{len(manifest)}", flush=True)
        if digest(src/name) != digest(dst/name):
            raise RuntimeError(f"Copy mismatch: {name}")


def redirect(src, dst):
    import _winapi
    if not src.is_dir() or not dst.is_dir() or src.resolve() != src:
        raise RuntimeError("Expected ordinary source and destination directories.")
    backup = src.with_name(src.name + ".before-Bablu-move")
    if os.path.lexists(backup):
        raise FileExistsError(backup)
    src.rename(backup)
    try:
        _winapi.CreateJunction(str(dst), str(src))
        if not src.samefile(dst):
            raise RuntimeError(f"Could not verify {src}")
    except Exception:
        # CreateJunction can leave an empty placeholder if Windows denies the link.
        # rmdir never traverses a junction and refuses non-empty directories.
        if os.path.lexists(src):
            src.rmdir()
        backup.rename(src)
        raise
    return backup


def check_closed():
    script = """$ErrorActionPreference='Stop'
    $apps = Get-CimInstance Win32_Process -Filter "Name='pythonw.exe' OR Name='python.exe' OR Name='electron.exe'"
    foreach ($app in $apps) {
        if ($app.CommandLine -match '(?i)(^|[\\\\/ "])(?:bablu[.]py|pet[.]cjs|repair_speech[.]py)(?:[" ]|$)') { exit 5 }
    }"""
    if subprocess.run(["powershell.exe", "-NoProfile", "-Command", script]).returncode:
        raise RuntimeError("Quit Bablu and its installers first. Windows must allow a process check.")


def refresh_environment(app):
    env = app / ".venv"
    python = env / "Scripts/python.exe"
    # Keep installed packages but regenerate the launchers with the new paths.
    venv.EnvBuilder(with_pip=False).create(env)
    repair = """
import importlib.metadata as md
import sys
from pip._vendor.distlib.scripts import ScriptMaker
maker = ScriptMaker(None, str(__import__('pathlib').Path(sys.executable).parent))
maker.clobber = True
maker.variants = {''}
for dist in md.distributions():
    for ep in dist.entry_points:
        if ep.group in ('console_scripts','gui_scripts'):
            maker.make(ep.name+' = '+ep.value, options={'gui':ep.group=='gui_scripts'})
"""
    subprocess.run([python, "-B", "-c", repair], cwd=app, check=True)
    subprocess.run([python, "-B", "-c", "import bablu, pymupdf, sounddevice, numpy, PIL"], cwd=app, check=True)
    return python


def remove_readonly(function, path, error):
    if not isinstance(error[1], PermissionError) or not os.path.isfile(path):
        raise error[1]
    os.chmod(path, stat.S_IWRITE)
    function(path)


def main():
    if SOURCE.drive.upper() != "C:" or SOURCE.name != "MR.BABLU" or not (SOURCE/"bablu.py").is_file():
        raise RuntimeError("Run this from the original MR.BABLU folder on C.")
    if not DEST.parent.is_dir() or os.path.lexists(DEST):
        raise RuntimeError(f"D: must be available and {DEST} must not already exist. No overwrite attempted.")
    if sys.prefix != sys.base_prefix or sys.version_info[:2] != (3,11):
        raise RuntimeError("Use the Windows Python 3.11 installation outside the project.")
    check_closed()
    print("Checking project files and local models...", flush=True)
    items = list(sources())
    manifests = {}
    for src, dst in items:
        if src.resolve() != src:
            raise RuntimeError(f"Already redirected: {src}")
        manifests[src] = inventory(src)
    total = sum(size for files in manifests.values() for size, _ in files.values())
    print(f"Moving {total/2**30:.2f} GiB to {DEST}. Keep this window open.")
    if shutil.disk_usage(DEST.parent).free < total + 1024**3:
        raise RuntimeError("Not enough free space on D.")
    DEST.mkdir()
    # Verify junction support before touching any original data.
    probe = DEST / ".link-test"
    probe.mkdir()
    target = DEST / ".target-test"
    target.mkdir()
    try:
        probe_backup = redirect(probe, target)
        probe.rmdir()
        probe_backup.rmdir()
        target.rmdir()
    except Exception:
        if probe.is_dir() and probe.resolve() == probe:
            probe.rmdir()
        target.rmdir()
        DEST.rmdir()
        raise
    app = items[0][1]
    for src, dst in items:
        copy_verified(src, dst, manifests[src])
    python = refresh_environment(app)
    check_closed()
    for src, dst in items:
        if inventory(src) != manifests[src]:
            raise RuntimeError(f"Source changed during transfer: {src}. Originals retained.")
    backups = []
    try:
        for src, dst in items[1:]:
            backups.append((src, dst, redirect(src, dst)))
        subprocess.run([python, "-B", "bablu.py", "--standby", "--smoke"], cwd=app, check=True, timeout=90)
        subprocess.run(["powershell.exe", "-NoProfile", "-File", str(app/"startup.ps1")], cwd=app, check=True)
    except Exception:
        for src, dst, backup in reversed(backups):
            if src.samefile(dst):
                src.rmdir()  # Remove the junction alone, never its contents.
                backup.rename(src)
        raise
    print(f"Verified installation and sign-in shortcut: {app}")
    print("The following original copies can now be removed:")
    originals = [(src, backup) for src, _, backup in backups] + [(SOURCE, SOURCE)]
    for _, path in originals:
        print(path)
    print("Removing the original OneDrive project also removes it from synced devices.")
    if input("Type REMOVE to permanently remove these verified originals, or Enter to keep backups: ").strip() == "REMOVE":
        check_closed()
        for src, path in originals:
            if path.resolve() != path or path.drive.upper() != "C:" or inventory(path) != manifests[src]:
                raise RuntimeError(f"Original changed. Keeping {path}")
            if path != SOURCE and path != src.with_name(src.name + ".before-Bablu-move"):
                raise RuntimeError(f"Unexpected backup path: {path}")
            shutil.rmtree(path, onerror=remove_readonly)
    subprocess.Popen([str(python.with_name("pythonw.exe")), "bablu.py", "--standby"], cwd=app)
    print("Bablu launched from D.")


if __name__ == "__main__":
    main()
