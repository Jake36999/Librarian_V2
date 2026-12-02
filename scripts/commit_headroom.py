"""Refuse to start a heavy job when the machine is close to its commit limit.

A full test run, a browser smoke and other programs together can exhaust commit (RAM plus page
file), and then an ordinary allocation fails with MemoryError in whatever process asks next (seen
2026-12-02: a MemoryError inside an unrelated test, and a screen flicker). This only measures; it
changes nothing. Use it before a heavy step:

    python scripts/commit_headroom.py            # exit 1 if less than 6 GB of commit is free
    python scripts/commit_headroom.py --min-gb 10

`ui/run-smoke.mjs` calls it first. Run heavy jobs one at a time.
"""
from __future__ import annotations

import argparse
import json
import sys

GB = 1024 ** 3


def commit_status() -> dict:
    """{'limit_gb', 'free_gb', 'used_pct'} for the whole machine (commit, not just RAM)."""
    if sys.platform == "win32":
        import ctypes

        class Status(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

        status = Status()
        status.dwLength = ctypes.sizeof(Status)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            raise OSError("GlobalMemoryStatusEx failed")
        limit, free = status.ullTotalPageFile, status.ullAvailPageFile   # the commit limit and what is left
    else:
        info = {}
        with open("/proc/meminfo", encoding="ascii") as handle:
            for line in handle:
                key, _, rest = line.partition(":")
                info[key] = int(rest.split()[0]) * 1024
        limit = info["CommitLimit"]
        free = max(0, limit - info["Committed_AS"])
    return {"limit_gb": round(limit / GB, 1), "free_gb": round(free / GB, 1),
            "used_pct": round(100 * (1 - free / limit), 1) if limit else 0.0}


def enough(status: dict, min_gb: float) -> bool:
    return status["free_gb"] >= min_gb


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--min-gb", type=float, default=6.0, help="least free commit, in GB, to proceed")
    args = parser.parse_args(argv)
    status = commit_status()
    ok = enough(status, args.min_gb)
    print(json.dumps({**status, "min_gb": args.min_gb, "ok": ok}))
    if not ok:
        print(f"Only {status['free_gb']} GB of commit is free ({status['used_pct']}% used). Close other heavy programs "
              "(renders, browsers, a second test run) and try again.", file=sys.stderr)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
