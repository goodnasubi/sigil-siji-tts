#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH=.
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 tests/stage2.py "$tmp"
FIXTURE_WAV="$tmp/example.wav" python3 -m unittest discover -s tests -v
