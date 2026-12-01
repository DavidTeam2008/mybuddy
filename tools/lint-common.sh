# shellcheck shell=bash
# Shared helpers for the SwiftLint and Semgrep gates. Sourced, not executed.

lint_usage() {
    cat >&2 <<'EOF'
usage: lint-<tool>.sh [--root PATH] [--changed|--staged|--all]

  --changed   Swift files changed against HEAD plus untracked files (default)
  --staged    Swift files staged for the next commit
  --all       every Swift file under Duiyi, DuiyiTests and DuiyiUITests
EOF
}

lint_init() {
    local default_root="$1"
    shift
    local root=""
    LINT_MODE="changed"
    while [[ $# -gt 0 ]]; do
        case "$1" in
            --root)
                [[ $# -ge 2 ]] || { printf 'FAIL: --root needs a path\n' >&2; exit 2; }
                root="$2"
                shift 2
                ;;
            --changed|--staged|--all)
                LINT_MODE="${1#--}"
                shift
                ;;
            -h|--help)
                lint_usage
                exit 0
                ;;
            *)
                printf 'FAIL: unknown argument: %s\n' "$1" >&2
                lint_usage
                exit 2
                ;;
        esac
    done
    if [[ -z "$root" ]]; then
        root="$default_root"
    fi
    LINT_ROOT="$(cd "$root" && pwd)"
    cd "$LINT_ROOT"
}

_lint_git_list() {
    local mode="$1"
    if [[ "$mode" == "staged" ]]; then
        if git rev-parse --verify HEAD >/dev/null 2>&1; then
            git diff --cached --name-only --diff-filter=ACMR HEAD -- '*.swift'
        else
            git diff --cached --name-only --diff-filter=ACMR -- '*.swift'
        fi
    else
        {
            git diff --name-only --diff-filter=ACMR HEAD -- '*.swift' 2>/dev/null || true
            git ls-files --others --exclude-standard -- '*.swift' 2>/dev/null || true
        } | sort -u
    fi
}

lint_collect_files() {
    LINT_FILES=()
    case "$LINT_MODE" in
        all)
            local dir
            for dir in Duiyi DuiyiTests DuiyiUITests; do
                [[ -d "$LINT_ROOT/$dir" ]] || continue
                while IFS= read -r -d '' file; do
                    LINT_FILES+=("$file")
                done < <(find "$LINT_ROOT/$dir" -type f -name '*.swift' -print0)
            done
            ;;
        staged|changed)
            if ! git -C "$LINT_ROOT" rev-parse --git-dir >/dev/null 2>&1; then
                printf 'FAIL: %s mode needs a git repository\n' "$LINT_MODE" >&2
                exit 2
            fi
            local file
            while IFS= read -r file; do
                [[ -n "$file" && -f "$LINT_ROOT/$file" ]] || continue
                LINT_FILES+=("$LINT_ROOT/$file")
            done < <(_lint_git_list "$LINT_MODE")
            ;;
    esac
}

lint_require_tool() {
    local tool="$1"
    if ! command -v "$tool" >/dev/null 2>&1; then
        printf 'FAIL: %s not found.\n' "$tool" >&2
        printf 'Install it and retry; see docs/agents/lint.md.\n' >&2
        exit 2
    fi
}

lint_require_config() {
    local config="$1"
    if [[ ! -f "$LINT_ROOT/$config" ]]; then
        printf 'FAIL: missing %s\n' "$config" >&2
        exit 2
    fi
}

lint_no_files() {
    if [[ ${#LINT_FILES[@]} -eq 0 ]]; then
        printf '%s: no Swift files in %s mode\n' "$(basename "$0")" "$LINT_MODE"
        exit 0
    fi
}
