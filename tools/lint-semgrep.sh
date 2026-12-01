#!/usr/bin/env bash
# Semgrep gate: run the repository's Swift red-line rules.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=tools/lint-common.sh
source "$SCRIPT_DIR/lint-common.sh"

lint_init "$(cd "$SCRIPT_DIR/.." && pwd)" "$@"
lint_collect_files
lint_no_files
lint_require_tool semgrep
lint_require_config .semgrep.yml

semgrep scan \
    --config "$LINT_ROOT/.semgrep.yml" \
    --error \
    --metrics=off \
    --disable-version-check \
    --quiet \
    "${LINT_FILES[@]}"
