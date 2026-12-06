"""Runs the feature tests against each broken version of the solution."""
import json
import subprocess
import sys
from pathlib import Path

job = json.loads(Path("/ctf/mutants.json").read_text())
python = Path("/app/pyproject.toml").exists()
command = ([sys.executable, "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider"] if python
           else [sys.executable, "/ctf/grade.py", "quick"])
killed = {}
for m in job["mutants"]:
    path = Path("/app", m["path"])
    original = path.read_text()
    path.write_text(m["text"])
    try:
        rc = subprocess.run([*command, job["test"]], capture_output=True,
                            timeout=60 if python else 200).returncode
    except subprocess.TimeoutExpired:
        rc = "timeout"
    path.write_text(original)
    killed[m["id"]] = "invalid" if rc == 97 else rc != 0
Path("/tmp/results.json").write_text(json.dumps(killed))
