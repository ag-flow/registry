#!/usr/bin/env bash
# Build a single rag-worker image.
# Usage: scripts/build.sh <worker>   e.g. scripts/build.sh outline
set -euo pipefail

worker="${1:-}"
if [ -z "$worker" ]; then
    echo "usage: $0 <worker>" >&2
    exit 2
fi

repo_root="$(cd "$(dirname "$0")/.." && pwd)"
dockerfile="$repo_root/img/$worker/Dockerfile"

if [ ! -f "$dockerfile" ]; then
    echo "error: $dockerfile not found" >&2
    exit 1
fi

image="ghcr.io/ag-flow/rag-worker-${worker}:latest"
echo "==> Building $image"
docker build -f "$dockerfile" -t "$image" "$repo_root"
echo "==> Built $image"
