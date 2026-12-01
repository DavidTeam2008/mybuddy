# Swift lint gates

> Operational how-to. Trigger: changing Swift code, `.swiftlint.yml`, `.semgrep.yml` or the lint scripts.
> The router and [`verification.md`](../verification.md) link here; this page is the only home of the install and rule policy.

## Scope

- SwiftLint enforces style and safety rules that are clean at the adoption baseline.
- Semgrep enforces Swift red lines: force try/cast, `fatalError`, `print` in product code, main-queue sync, direct `UserDefaults.standard`, and unsafe runtime escapes.
- Both gates run on `Duiyi/`, `DuiyiTests/` and `DuiyiUITests/`.
- The gate is a ratchet: only rules that currently pass are enabled. Add a rule only after `tools/lint.sh --all` is clean with it.

## Install

```bash
brew install swiftlint semgrep
```

SwiftLint's Homebrew formula requires a full Xcode installation. If `xcode-select -p` points at CommandLineTools, install the portable binary from the [SwiftLint 0.65.1 release](https://github.com/realm/SwiftLint/releases/tag/0.65.1) instead and put `swiftlint` on `PATH`. The gate points `DYLD_FRAMEWORK_PATH` at the CommandLineTools `sourcekitdInProc` framework in that case; a full Xcode install needs no override. Semgrep needs no Xcode.

When files are selected, a missing tool or missing config exits 2 with this page as the hint; a violation exits non-zero from the tool. If Homebrew's Python link step conflicts, `uv tool install semgrep` is an isolated alternative.

## Commands

```bash
tools/lint.sh --changed   # default: changed against HEAD plus untracked files
tools/lint.sh --staged    # files staged for the next commit; used by pre-commit
tools/lint.sh --all       # every project Swift file
tools/lint-swift.sh --all # one tool only
tools/lint-semgrep.sh --all
```

`tools/lint.sh` runs both tools and exits non-zero if either fails. The pre-commit hook runs `tools/lint.sh --staged` after `tools/check-static.sh`; do not bypass it with `--no-verify`.

## SwiftLint policy

- `.swiftlint.yml` uses `only_rules`, so a default-rule change in a future SwiftLint release cannot silently expand the gate.
- `tools/lint-swift.sh` runs `swiftlint lint --strict`: warnings are errors.
- `file_length` is 1800/2200 and `line_length` is 340/400 to grandfather the largest existing files; lower them only after the tree supports it.
- `force_cast`, `force_try`, `fatal_error_message` and the whitespace/import rules are the safety core. `force_unwrapping` is deferred until the remaining test-fixture force unwraps are converted; add it when that cleanup lands.

## Semgrep policy

- `.semgrep.yml` rules are local, `languages: [swift]`, and all `severity: ERROR`.
- `print` is excluded in `DuiyiTests/` and `DuiyiUITests/`; test diagnostics may print.
- Semgrep runs with `--metrics=off` and `--disable-version-check`; the gate makes no network call.
- Adding a rule requires a fixture that fails and a clean full scan.

## Verification

- `tools/lint.sh --all` → exit 0 at baseline.
- `tools/test-tools.sh` → stub-based tests cover staged/changed/all selection, missing tools, missing config, exit propagation, both-tool orchestration and config drift.
- The pre-commit hook is the enforcement point; a manual `--all` run is the pre-PR check.
