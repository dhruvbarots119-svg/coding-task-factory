#!/bin/bash
# Grades the repository in /app and writes the reward for Harbor.
set -u
cd /app

# Use the repository's own tests and configuration, whatever the solver did to them.
git checkout -q cf19179e8e2fd54c601378cec9e0d21bb12b6fb1 -- tests pyproject.toml
git clean -fdxq tests
rm -f conftest.py pytest.ini .pytest.ini tox.ini setup.cfg

cp /tests/test_context_resolved_param_types.py tests/test_context_resolved_param_types.py
mkdir -p /logs/verifier
python /tests/grade.py grade
