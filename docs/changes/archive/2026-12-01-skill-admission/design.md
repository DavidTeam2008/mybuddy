# Change design: skill-admission

> Status: archived
> Provenance: mybuddy@3614b71
> Archived: 2026-12-01
> Reason: merged into docs/specs/skill-admission.md
> Superseded by: ../../../specs/skill-admission.md
> Issue: #120
> Base: 3614b71

## Decisions

1. Option A: deterministic admission rules SA1–SA8 — chosen because a new skill no longer requires a checker constant and every condition is testable.
2. Option B: keep the fixed `PROJECT_SKILLS` allowlist and add one path for `harness-audit` — rejected because every future skill repeats the checker/rules/test edit and the list becomes the entropy it is meant to prevent.
3. Option C: remove the guard and rely on review only — rejected because the repo already treats `SKILL.md` as an executable instruction surface and the pre-commit H1 guard exists.
4. Deny-by-default over `.claude/**` instead of an `endswith("SKILL.md")` filter — chosen because `skill.md`, support files, `commands/agents/settings` and gitlinks otherwise bypass the guard; the filter also misses git C-quoted non-ASCII paths.
5. Canonical bytes plus a single backticked repo-root pointer instead of a YAML parser or semantic heuristics — chosen because runtime/parser parity and heuristic false positives make the gate unstable; the repo skills already use the backticked `docs/agents/...` form.
6. Index-only, same-commit program page and registry row instead of a worktree fallback — chosen because a worktree-only page is not in the commit and `git add -N` leaves an empty blob that `git cat-file -e :path` accepts.
7. Closed `LEGACY_SKILLS` grandfather list instead of retrofitting the four existing skills — chosen because their long descriptions, tables and missing explicit flag are existing contracts; changing them is a separate decision.

## Risks

| Risk | Impact | Mitigation |
| --- | --- | --- |
| `--no-verify`, cherry-pick/rebase/fast-forward or server-side merge bypasses the hooks | An unadmitted skill can land outside the normal commit path | v1 states the hooks govern normal commits and clean non-fast-forward merges only; CI/CODEOWNERS is a follow-up. Do not claim the gate is unbypassable. |
| Clean non-fast-forward merge skips pre-commit | Incoming `.claude/` changes land without H1 | `.githooks/pre-merge-commit` runs the same guard; a temp-repo merge test proves the abort. |
| Program page content is not semantically checked | A thin SKILL.md can point at an operation page with arbitrary instructions | `docs/agents/*.md` stays under docs review; CODEOWNERS/content gate is a follow-up. |
| `verify-*` SKILL.md contains an in-file sync loop | Add-only immutability conflicts with the documented update step | Grandfather the four skills; resolve the sync loop in a separate decision. |
| Threshold numbers exist in both the rule page and checker constants | Page and verdicts drift | A mutation test parses the page numbers and compares them with the checker constants. |
| H1 is not reachable through `--rules` and returns before `--json`/`--baseline` | Users cannot diagnose admission failures; baseline can hide them | Add H1 to the catalog and `--rules`; state that H1 is not softened by `--baseline`/`--warn-only`; support `--json` or fail explicitly. |
| The four legacy skills do not match the canonical template | A naive checker blocks the existing repo | `LEGACY_SKILLS` exempts them; no SKILL.md edits in this change. |
| Temp-repo tests inherit global git config | Flaky or falsely passing admission tests | Use `GIT_CONFIG_GLOBAL=/dev/null`, explicit user/email, `core.autocrlf=false`, `diff.renames=false`; construct modes with `git update-index`. |

## Verification

- `python3 -I tools/check-docs.py` → 0 findings.
- `python3 -I tools/test-check-docs.py` → every admission case, the real pre-commit hook chain, the pre-merge-commit abort and the staged/worktree drift guard pass.
- `tools/test-tools.sh` → 13 Python tests and the checker mutation suite pass.
- Manual: in a temp git repo, stage a valid skill + `docs/agents/<topic>.md` + `docs/skills-map.md` row and run `.githooks/pre-commit`; repeat with each invalid variant (path, frontmatter, body, pointer, page/registry, mode, orphan HEAD, intent-to-add, post-admission drift) and confirm `H1 SA<n>`.
- `git diff -- .claude/skills` → empty (no existing SKILL.md edited).

## Rollback

Revert the PR: restore `PROJECT_SKILLS` and the previous H1, remove `docs/agents/skill-admission.md` and its registrations from `docs/README.md`, `docs/ownership-matrix.tsv`, `docs/skills-map.md`, remove `.githooks/pre-merge-commit` and its `tools/install-hooks.sh` entry, and restore the previous `AGENTS.md`/`docs/AGENTS.md` line. No product code, product tests or product specs are affected; the research page remains as evidence.
