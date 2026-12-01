#!/usr/bin/env bash
# Dry-run by default; --apply prunes old .device-state run topics.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
exec python3 -I "$ROOT/tools/device-state-gc.py" --root "$ROOT" "$@"
