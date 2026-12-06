#!/bin/bash
set -eu
cd /app
git apply --verbose /solution/solution.patch
