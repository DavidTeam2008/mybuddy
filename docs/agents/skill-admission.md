# Project skill admission

> Operational how-to. Trigger: adding a repo-owned skill under `.claude/skills/`.
> The router and directory rules link here; the conditions below are enforced by `tools/check-docs.py` H1.

## Scope

- Applies to repo-owned project skills under `.claude/skills/`.
- Third-party/plugin skills are never edited. The four tracked repo skills are grandfathered: `record-change`, `archive-change`, `verify-tts-text-fidelity`, `verify-utterance-identity`.
- `skill-admission` v1 admits only a new `.claude/skills/<kebab>/SKILL.md`. It does not admit command, agent or settings paths under `.claude/`; changing those needs a separate policy.
- The skill file is a thin pointer. The operational content lives in one `docs/agents/<topic>.md` program page, and the registry row lives in [`skills-map.md`](../skills-map.md).

## Conditions

| ID | Condition |
| --- | --- |
| SA1 | Path and name: the staged path is exactly the canonical skill path; the directory name is lowercase kebab-case and does not repeat a tracked skill name case-insensitively. |
| SA2 | Add-only: the staged set may contain only new canonical skill paths. Any other staged path under `.claude/` — a lowercase `skill.md`, a support file, a command/agent/settings path, a deletion or a rename — fails. |
| SA3 | Regular, non-empty file: index stage 0, mode exactly `100644`, non-empty blob. Symlinks, executables, gitlinks and intent-to-add empty blobs fail. |
| SA4 | Canonical frontmatter: the file is valid UTF-8 and starts with `---`, ends the first frontmatter block with `---`, and contains exactly `name`, `description` and `disable-model-invocation: true` in that order. The name equals the directory; the description is one double-quoted line of 1–200 characters with no quote or backslash. BOM, CR, block scalars, tags/anchors, duplicate keys, unknown keys and indentation fail. |
| SA5 | Thin body: the file ends with exactly one newline; after the closing `---`, one leading blank line is dropped. The body is at most 20 lines and 1500 characters (code points, excluding newlines), uses only `\n`, is at most 16 KB in the blob, and contains no absolute local path. |
| SA6 | Single pointer: the body contains exactly one distinct backticked repo-root path matching `docs/agents/<kebab>.md`, at least once. Markdown links, external URLs, `..`, backslashes, fragments and any other path-shaped token fail. Absolute local paths are SA5, not SA6. |
| SA7 | Same-commit program page and registry: the target program page is staged as added or modified in the same commit, index stage 0, mode `100644`, non-empty; [`skills-map.md`](../skills-map.md) is staged and this commit adds a row whose first cell is exactly `` `<name>` (repo skill) `` and which names the same program page. A worktree-only page, a page deleted in the same commit, a stale row or a row for another page fails. |
| SA8 | Standing invariants: every canonical tracked project skill has a skills-map row; a non-legacy row names a tracked `docs/agents` page and matches the body pointer; every `(repo skill)` row names a tracked or newly staged skill. A tracked non-canonical path is SA1. The four legacy skills are exempt from the page-pointer rule but still need a row. |

The four numbers enforced by H1 are `body_lines=20, body_chars=1500, description_chars=200, blob_bytes=16384`; the mutation suite compares them with the rule page.

## Canonical SKILL.md

```markdown
---
name: example-skill
description: "One line, 1-200 characters, no double quotes or backslashes."
disable-model-invocation: true
---

Read `docs/agents/example.md` and follow it for the requested scope. This is an explicit skill: do not commit, create issues, or edit product code.
```

The body is a pointer, not a second rule page. Put the procedure, commands, thresholds and examples in the program page.

## Canonical registry row

```markdown
| `example-skill` (repo skill) | `docs/agents/example.md` | the skill's output or evidence path | thin pointer; admitted per this page |
```

The first cell is exact. The registry row and the program page are both staged with the skill; the program page is also registered in [`../README.md`](../README.md) like every other `docs/agents` page.

## Checker mapping

- The pre-commit hook runs `python3 -I tools/check-docs.py --guard-skills`; H1 reports `H1 SA<n>` with the skill path. `.githooks/pre-merge-commit` runs the same guard for clean non-fast-forward merges.
- `python3 -I tools/check-docs.py --rules H1` runs the same check for diagnosis; the default checker run also includes H1. An unborn HEAD still runs admission over the staged `.claude/` set; standing invariants start after the first commit.
- H1 findings are blocking. They are not suppressed by `--baseline` or softened by `--warn-only`. Exit 1 is a policy failure; exit 2 is a git plumbing failure.
- The checker reads the index, not the worktree, for the skill, the program page and [`skills-map.md`](../skills-map.md). A file that is only in the worktree does not satisfy admission. The pre-commit hook refuses to run a staged checker, test suite or rule page that differs from the worktree, so the committed version is the one that passed.
- The mutation suite in `tools/test-check-docs.py` is the calibration; do not change an SA condition without changing the rule page, the checker and that suite in the same commit. The pre-commit hook runs the suite when the checker, the test suite or this page is staged.

## Migration

1. The four tracked skills keep their current `SKILL.md` files and stay in the closed `LEGACY_SKILLS` set. Their skills-map rows remain; the two adapter rows name their existing `record-change` and `archive-change` program pages.
2. A new project skill is one commit: the canonical `SKILL.md`, its `docs/agents` program page, the `skills-map.md` row and the `docs/README.md` registration.
3. `LEGACY_SKILLS` is a closed grandfather list. Adding a new skill never edits it; changing an SA condition is a rule-page change plus checker and test changes.

## Non-goals and residual risks

- This is an anti-entropy admission gate, not a sandbox. The program page content is review-owned; the checker does not judge its semantics.
- The pre-commit and pre-merge-commit hooks are local gates. `--no-verify`, cherry-pick, rebase, fast-forward merges and server-side PR merges can bypass them; CI and CODEOWNERS are follow-ups.
- v1 does not support modifying, retiring or renaming a tracked skill. The `verify-*` in-file sync loop is an existing conflict that needs a separate decision.
- The four legacy skills do not match the canonical template; they are grandfathered, not retrofitted.
