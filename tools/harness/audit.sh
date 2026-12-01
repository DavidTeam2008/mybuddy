#!/usr/bin/env bash
# Read-only harness audit. Writes only under .device-state/harness/ unless
# --publish is explicit.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
SCOPE="all"
FULL=0
PUBLISH=0
BASELINE=""

usage() {
    cat >&2 <<'EOF'
usage: tools/harness/audit.sh [--scope SCOPE] [--full] [--publish] [--baseline FILE]

  --scope     all | instructions | code | docs | tests | doc-code (default: all)
  --all       shortcut for --scope all
  --full      also run tools/test-unit.sh (explicit; not used by the default shadow run)
  --publish   copy the report to docs/research/ and add its index row; requires a clean tree
  --baseline  previous metrics.json for a grade diff
EOF
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --scope)
            [[ $# -ge 2 ]] || { usage; exit 2; }
            SCOPE="$2"
            shift 2
            ;;
        --all)
            SCOPE="all"
            shift
            ;;
        --full)
            FULL=1
            shift
            ;;
        --publish)
            PUBLISH=1
            shift
            ;;
        --baseline)
            [[ $# -ge 2 ]] || { usage; exit 2; }
            BASELINE="$2"
            shift 2
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            printf 'FAIL: unknown argument: %s\n' "$1" >&2
            usage
            exit 2
            ;;
    esac
done

if [[ "$PUBLISH" == 1 && "$SCOPE" != "all" ]]; then
    printf 'FAIL: --publish requires --scope all\n' >&2
    exit 2
fi

if [[ "$FULL" == 1 ]]; then
    "$ROOT/tools/test-unit.sh"
fi

SHORT_SHA="$(git -C "$ROOT" rev-parse --short HEAD)"
STAMP="$(date +%Y-%m-%d)"
OUT_DIR="$ROOT/.device-state/harness/$STAMP-$SHORT_SHA"
mkdir -p "$OUT_DIR"

python3 -I "$ROOT/tools/harness/audit.py" \
    --root "$ROOT" \
    --rubric "$ROOT/tools/harness/rubric.json" \
    --with-tools \
    --json \
    "$SCOPE" > "$OUT_DIR/metrics.json"

SCORE_ARGS=(
    --metrics "$OUT_DIR/metrics.json"
    --rubric "$ROOT/tools/harness/rubric.json"
    --report "$OUT_DIR/report.md"
)
if [[ -n "$BASELINE" ]]; then
    SCORE_ARGS+=(--baseline "$BASELINE")
fi
python3 -I "$ROOT/tools/harness/score.py" "${SCORE_ARGS[@]}"

if [[ "$PUBLISH" == 1 ]]; then
    python3 -I "$ROOT/tools/harness/publish.py" \
        --root "$ROOT" \
        --report "$OUT_DIR/report.md" \
        --date "$STAMP"
fi

printf 'audit: %s\n' "$OUT_DIR/report.md"
