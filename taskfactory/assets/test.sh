#!/bin/bash
# Grades the repository in /app and writes the reward for Harbor.
set -u
cd /app

# Use the repository's own tests and configuration, whatever the solver did to them.
git checkout -q {base_commit} -- {tests} pyproject.toml
git clean -fdxq {tests}
rm -f conftest.py pytest.ini .pytest.ini tox.ini setup.cfg

cp /tests/{test_file} {tests}/{test_file}
mkdir -p /logs/verifier
python /tests/grade.py grade
