#!/usr/bin/env bash
# Run both Swift lint gates. The pre-commit hook uses --staged.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=tools/lint-common.sh
source "$SCRIPT_DIR/lint-common.sh"

lint_init "$(cd "$SCRIPT_DIR/.." && pwd)" "$@"

status=0
"$SCRIPT_DIR/lint-swift.sh" --root "$LINT_ROOT" "--$LINT_MODE" || status=$?
"$SCRIPT_DIR/lint-semgrep.sh" --root "$LINT_ROOT" "--$LINT_MODE" || status=$?
exit "$status"
