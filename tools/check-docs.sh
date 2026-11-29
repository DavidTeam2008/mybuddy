#!/usr/bin/env bash
# Documentation gate. Warn-only against the checked-in baseline.
# Run from anywhere; it resolves the repo root itself.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
exec python3 -I "$ROOT/tools/check-docs.py" \
    --root "$ROOT" \
    --warn-only \
    --baseline "$ROOT/tools/check-docs-baseline.json" \
    "$@"
