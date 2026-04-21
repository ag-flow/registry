#!/usr/bin/env bash
# Build every rag-worker image. A worker is any directory under img/
# that contains a Dockerfile.
set -euo pipefail

repo_root="$(cd "$(dirname "$0")/.." && pwd)"

for dockerfile in "$repo_root"/img/*/Dockerfile; do
    worker="$(basename "$(dirname "$dockerfile")")"
    "$repo_root/scripts/build.sh" "$worker"
done
