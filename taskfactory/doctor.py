"""Checks the machine before a run, so problems show up in seconds and not after an hour."""

from __future__ import annotations

import shutil
import subprocess

from . import llm
from .sandbox import MIN_FREE_GB


def _run(*command: str) -> tuple[bool, str]:
    try:
        p = subprocess.run(command, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, str(e)
    return p.returncode == 0, (p.stdout or p.stderr).strip()


def problems(need_model: bool) -> list[tuple[str, str]]:
    """What is wrong, and how to fix it."""
    found = []
    if not _run("docker", "info")[0]:
        found.append(("Docker is not running", "start Docker Desktop, or run: colima start"))
    ok, version = _run("harbor", "--version")
    if not ok or not version.split()[-1].startswith("0.25."):
        found.append((f"Harbor 0.25 not found ({version or 'not installed'})",
                      'pip install "harbor==0.25.*"'))
    if not _run("git", "--version")[0]:
        found.append(("Git is not installed", "install Git"))
    free = shutil.disk_usage(".").free / 1e9
    if free < MIN_FREE_GB:
        found.append((f"only {free:.1f} GB of disk space left", f"free at least {MIN_FREE_GB} GB"))
    if need_model:
        try:
            llm.provider()
        except llm.ModelUnavailable as e:
            found.append(("no model access", str(e)))
    return found


def check(need_model: bool) -> bool:
    found = problems(need_model)
    for problem, fix in found:
        print(f"PROBLEM  {problem}\n   fix:  {fix}")
    if not found:
        print("Machine is ready.")
    return not found
