#!/bin/bash
# Grades the repository in /app and writes the reward for Harbor.
set -u
cd /app

# Use the repository's own tests and configuration, whatever the solver did to them.
git checkout -q {base_commit} -- {restore}
git clean -fdq {tests}

cp /tests/{test_file} {tests}/{test_file}
mkdir -p /logs/verifier
python3 /tests/grade.py grade
