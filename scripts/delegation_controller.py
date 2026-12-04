#!/usr/bin/env python
"""Compatibility entry for historical pilot commands.

Ticket execution uses resource_librarian.development.controller with a Core-owned
worker. The retained CLI factory below is only the explicit historical pilot.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

_SCRIPTS = Path(__file__).resolve().parent
if str(_SCRIPTS.parent / "src") not in sys.path:
    sys.path.insert(0, str(_SCRIPTS.parent / "src"))
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

# The controller's public surface, re-exported by name for the historical entry
# point and its callers (the same names the script defined before packaging).
from resource_librarian.development.common import (  # noqa: E402,F401
    MAX_OUTPUT_TOKENS, SECRET_PATTERNS, atomic_json, atomic_text, sha256)
from resource_librarian.development.controller import (  # noqa: E402,F401
    FILE_BLOCK, CheckRun, Worker, WorkerResult, environment_identity, log_tail,
    parse_files, patch_files, run_check, run_package, venv_command)

def runner_worker(
    *,
    model: str,
    pool: str,
    budget_usd: float,
    agent: str,
    package_path: Path,
    out_dir: Path,
    max_output_tokens: int,
    timeout_s: float,
    venv_python: Path,
    runner_path: Path,
    ledger_path: Path | None = None,
    call_cap_usd: float = 0.25,
    no_thinking: bool = False,
) -> Worker:
    """Return a Worker that calls the runner as a subprocess."""
    package = json.loads(package_path.read_text(encoding="utf-8"))
    package_id = package["admission"]["package_id"]

    def worker(
        instruction_text: str,
        files: list[str],
        worktree: Path,
        parent_run_id: str,
        round_no: int,
    ) -> WorkerResult:
        brief_dir = out_dir / "briefs"
        brief_dir.mkdir(parents=True, exist_ok=True)
        brief_path = brief_dir / f"round-{round_no}.txt"
        atomic_text(brief_path, instruction_text)

        cmd = [
            str(venv_python),
            str(runner_path),
            "--task", f"{package_id}-r{round_no}",
            "--work-package", str(package_path),
            "--pool", pool,
            "--total-budget-usd", str(budget_usd),
            "--call-cap-usd", str(call_cap_usd),
            "--agent", agent,
            "--model", model,
            "--role", "drafter" if round_no == 0 else "builder",
            "--instruction-file", str(brief_path),
            "--export-root", str(worktree),
            "--max-output-tokens", str(max_output_tokens),
            "--timeout", str(timeout_s),
        ]
        if ledger_path is not None:
            cmd += ["--ledger", str(ledger_path)]
        if no_thinking:
            cmd.append("--no-thinking")
        if parent_run_id:
            cmd += ["--parent-run", parent_run_id]
        for f in files:
            cmd += ["--file", f]

        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"

        proc = subprocess.run(
            cmd, capture_output=True, text=True, env=env, check=False,
        )
        stderr_tail = proc.stderr[-2000:] if proc.stderr else ""

        # Parse the last stdout line as JSON.
        run_id = ""
        output_text = ""
        if proc.stdout:
            last_line = proc.stdout.strip().splitlines()[-1]
            try:
                info = json.loads(last_line)
                run_id = info.get("run_id", "")
                output_path = info.get("output", "")
                if output_path:
                    output_text = Path(output_path).read_text(encoding="utf-8")
            except (json.JSONDecodeError, OSError):
                pass

        if proc.returncode not in (0, 3):
            return WorkerResult(run_id, "", proc.returncode, stderr_tail)
        return WorkerResult(run_id, output_text, proc.returncode, stderr_tail)

    return worker


# ---------------------------------------------------------------------------
# Main package runner
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path, help="work package JSON")
    parser.add_argument("brief", type=Path, help="brief text file")
    parser.add_argument("--model", required=True)
    parser.add_argument("--pool", required=True)
    parser.add_argument("--total-budget-usd", type=float, required=True)
    parser.add_argument("--agent", default="controller")
    parser.add_argument("--out-dir", type=Path, default=None)
    parser.add_argument("--max-output-tokens", type=int, default=12000)
    parser.add_argument("--timeout", type=float, default=900)
    parser.add_argument("--ledger", type=Path, default=None,
                        help="shared schema-2 ledger used by every delegated call")
    parser.add_argument("--call-cap-usd", type=float, default=0.25)
    parser.add_argument("--no-thinking", action="store_true",
                        help="request a direct bounded response from compatible models")
    args = parser.parse_args(argv)
    # Refuse here, not after the lead has prepared a run: the runner would
    # refuse every call and the controller would report "repeated_failure".
    if not 1 <= args.max_output_tokens <= MAX_OUTPUT_TOKENS:
        raise SystemExit(f"--max-output-tokens must be between 1 and {MAX_OUTPUT_TOKENS}")

    repository = _SCRIPTS.parent
    if (repository / ".venv" / "Scripts" / "python.exe").exists():
        venv_python = repository / ".venv" / "Scripts" / "python.exe"
    else:
        venv_python = repository / ".venv" / "bin" / "python"

    package = json.loads(args.package.read_text(encoding="utf-8"))
    package_id = package["admission"]["package_id"]
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    out_dir = args.out_dir or (repository / "tmp" / "delegation-runs" / f"{package_id}-{ts}")

    worker = runner_worker(
        model=args.model,
        pool=args.pool,
        budget_usd=args.total_budget_usd,
        agent=args.agent,
        package_path=args.package,
        out_dir=out_dir,
        max_output_tokens=args.max_output_tokens,
        timeout_s=args.timeout,
        venv_python=venv_python,
        runner_path=_SCRIPTS / "delegate_deepinfra.py",
        ledger_path=args.ledger,
        call_cap_usd=args.call_cap_usd,
        no_thinking=args.no_thinking,
    )

    record = run_package(
        args.package,
        args.brief,
        worker=worker,
        repository=repository,
        venv_python=venv_python,
        out_dir=out_dir,
        max_reply_tokens=args.max_output_tokens,
    )

    completion = record["completion"]
    disposition = completion["proposed_disposition"]
    rounds = completion["repair_rounds"]
    run_ids = completion.get("run_ids", [])
    escalation = completion.get("escalation", {})

    print(f"disposition: {disposition}")
    print(f"rounds: {rounds}")
    print(f"run ids: {', '.join(run_ids) if run_ids else '(none)'}")
    if escalation:
        print(f"escalation: {escalation.get('reason', '')}")
    print(f"out dir: {out_dir}")

    if disposition == "accept":
        return 0
    elif disposition == "escalate":
        return 2
    else:
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
