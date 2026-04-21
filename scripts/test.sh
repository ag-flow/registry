#!/usr/bin/env bash
# Run a worker's pytest suite.
# Usage: scripts/test.sh <worker>
set -euo pipefail

worker="${1:-}"
if [ -z "$worker" ]; then
    echo "usage: $0 <worker>" >&2
    exit 2
fi

repo_root="$(cd "$(dirname "$0")/.." && pwd)"
cd "$repo_root"

PYTHONPATH="$repo_root/src" pytest "src/$worker/tests/" -v
