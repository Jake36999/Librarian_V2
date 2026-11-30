"""The operating system's own folder dialog, shown by the Core on the person's machine.

A browser cannot hand a web page a folder's full path, but the Core runs on the same computer as the
person, so it can ask the system to show its dialog and return the path they chose. The dialog runs in a
short-lived child process (a GUI toolkit wants its own main thread and must never block the Core), with
the dialog kept in front of other windows. A headless or remote Core, or one without tkinter, answers that
it cannot show a dialog; the person then pastes a path instead. The chosen path is only a string the
person picked: choosing a folder grants nothing, and the folder tools still decide what may be read.
"""
from __future__ import annotations

import subprocess
import sys

_SCRIPT = (
    "import sys, tkinter\n"
    "from tkinter import filedialog\n"
    "root = tkinter.Tk(); root.withdraw(); root.attributes('-topmost', True)\n"
    "path = filedialog.askdirectory(title=sys.argv[1], mustexist=True)\n"
    "sys.stdout.write(path or '')\n"
)


def pick_folder(title: str = "Choose a folder", timeout: float = 300.0) -> dict:
    """{'path': '<chosen folder>'}, {'cancelled': True}, or {'unavailable': '<why>'}."""
    try:
        done = subprocess.run([sys.executable, "-c", _SCRIPT, (title or "Choose a folder")[:120]],
                              capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"cancelled": True}
    except OSError as exc:
        return {"unavailable": f"the folder dialog could not start: {exc}"}
    if done.returncode != 0:
        return {"unavailable": "this computer cannot show a folder dialog here; paste the path instead"}
    path = done.stdout.strip()
    return {"path": path.replace("\\", "/")} if path else {"cancelled": True}
