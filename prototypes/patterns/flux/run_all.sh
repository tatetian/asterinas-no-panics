#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
export TMPDIR="$PWD/.work"
mkdir -p "$TMPDIR"
exec python3 check.py "$@"
