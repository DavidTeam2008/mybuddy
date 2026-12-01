#!/usr/bin/env bash
# SwiftLint gate: lint changed, staged or all Swift files with warnings as errors.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=tools/lint-common.sh
source "$SCRIPT_DIR/lint-common.sh"

lint_init "$(cd "$SCRIPT_DIR/.." && pwd)" "$@"
lint_collect_files
lint_no_files
lint_require_tool swiftlint
lint_require_config .swiftlint.yml

# SwiftLint loads sourcekitdInProc. A CommandLineTools-only install exposes it
# under its own lib directory; a full Xcode install needs no override.
if [[ -z "${DYLD_FRAMEWORK_PATH:-}" ]] \
    && command -v xcode-select >/dev/null 2>&1 \
    && xcode-select -p 2>/dev/null | grep -q 'CommandLineTools'; then
    clt_lib="/Library/Developer/CommandLineTools/usr/lib"
    if [[ -d "$clt_lib/sourcekitdInProc.framework" ]]; then
        export DYLD_FRAMEWORK_PATH="$clt_lib"
    fi
fi

swiftlint lint \
    --strict \
    --quiet \
    --force-exclude \
    --config "$LINT_ROOT/.swiftlint.yml" \
    "${LINT_FILES[@]}"
