"""Runs code inside the same Docker image the published tasks use."""

from __future__ import annotations

import io
import json
import shutil
import subprocess
import tarfile
import threading
import time
from pathlib import Path

from .config import REPO

ASSETS = Path(__file__).parent / "assets"
IMAGE = f"taskfactory-{REPO.name}:{REPO.base_commit[:12]}"
MARK = "@@RESULTS@@"
_slots = threading.Semaphore(2)      # containers at once; laptops have little memory


class SandboxError(RuntimeError):
    """The code under test misbehaved: it crashed, hung or printed nothing."""


class DockerUnavailable(RuntimeError):
    """Docker itself failed, so no result says anything about the task."""


MIN_FREE_GB = 3


def check_space() -> None:
    """Stop before filling the disk: a full disk harms the whole computer, not only this run."""
    free = shutil.disk_usage(".").free / 1e9
    if free < MIN_FREE_GB:
        raise DockerUnavailable(f"only {free:.1f} GB of disk space left, at least {MIN_FREE_GB} GB needed")


def dockerfile() -> str:
    text = (ASSETS / REPO.dockerfile).read_text()
    for key in ("name", "version", "url", "base_commit"):
        text = text.replace("{" + key + "}", getattr(REPO, key))
    return text


def build_image() -> None:
    check_space()
    p = subprocess.run(["docker", "build", "-t", IMAGE, "-"], input=dockerfile(),
                       capture_output=True, text=True)
    if p.returncode:
        raise DockerUnavailable(f"docker build failed:\n{p.stderr[-3000:]}")


def _run(files: dict[str, str], command: str, timeout: int) -> dict:
    """Unpack `files` (absolute path -> text), run `command`, return /tmp/results.json."""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tar:
        for path, text in files.items():
            data = text.encode()
            info = tarfile.TarInfo(path.lstrip("/"))
            info.size, info.mode = len(data), 0o644
            info.mtime = time.time()        # build tools skip files that look old
            tar.addfile(info, io.BytesIO(data))
    script = (f"tar -x -C / && cd /app && ({command}) >/tmp/log 2>&1; tail -c 3000 /tmp/log; "
              f"echo; echo '{MARK}'; cat /tmp/results.json")
    with _slots:
        try:
            p = subprocess.run(["docker", "run", "--rm", "-i", "--network", "none", IMAGE,
                                "sh", "-c", script], input=buf.getvalue(),
                               capture_output=True, timeout=timeout)
        except subprocess.TimeoutExpired as e:
            raise SandboxError(f"container timed out after {timeout}s") from e
    if p.returncode in (125, 126, 127) or b"Cannot connect to the Docker daemon" in p.stderr:
        raise DockerUnavailable(p.stderr.decode(errors="replace")[-500:])
    out = p.stdout.decode(errors="replace")
    log, _, result = out.partition(MARK)
    if not result.strip():
        raise SandboxError(f"no results from container:\n{log}\n{p.stderr.decode()[-1500:]}")
    return json.loads(result)


def run_tests(files: dict[str, str], *args: str, timeout: int = 600) -> dict[str, list[str]]:
    """Run tests on the base commit plus `files` (repo-relative path -> text)."""
    payload = {f"/app/{k}": v for k, v in files.items()}
    payload["/ctf/grade.py"] = (ASSETS / REPO.grader).read_text()
    return _run(payload, "python3 /ctf/grade.py run /tmp/results.json " + " ".join(args), timeout)


def run_mutants(files: dict[str, str], test: str, mutants: list[dict]) -> dict[str, bool | str]:
    """Return {mutant id: caught by the feature tests, or "invalid" if it does not build}."""
    payload = {f"/app/{k}": v for k, v in files.items()}
    payload["/ctf/mutants.json"] = json.dumps({"test": test, "mutants": mutants})
    payload["/ctf/grade.py"] = (ASSETS / REPO.grader).read_text()
    payload["/ctf/mutants.py"] = (ASSETS / "mutants.py").read_text()
    return _run(payload, "python3 /ctf/mutants.py", 200 * len(mutants) + 120)
