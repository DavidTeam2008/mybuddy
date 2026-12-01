# Change proposal: skill-admission

> Status: archived
> Provenance: mybuddy@3614b71
> Archived: 2026-12-01
> Reason: merged into docs/specs/skill-admission.md
> Superseded by: ../../../specs/skill-admission.md
> Issue: #120
> Base: 3614b71

## Why

`tools/check-docs.py` currently admits project skills through a fixed `PROJECT_SKILLS` allowlist (`record-change`, `archive-change`); the H1 staged-skill guard rejects every other `.claude/skills/**/SKILL.md`. The fixed list blocks the planned `harness-audit` skill and turns each future skill into a checker edit plus a rules edit. It also leaves `skill.md`, support files and `.claude/commands|agents|settings` outside the guard. The audit, the SA1–SA8 design and the 4-perspective review are recorded in `docs/research/harness-engineering-evaluation-2026-11-30.md` §5.7.

## What Changes

- Add a `skill-admission` capability: new project skills are admitted by SA1–SA8 instead of a per-path allowlist.
- Replace `PROJECT_SKILLS` with a closed `LEGACY_SKILLS` grandfather list and a deterministic H1 admission check; add H1 to the rule catalog and `--rules`, run it in pre-commit and pre-merge-commit, and refuse a staged checker/test/rule page that differs from the worktree.
- Add `docs/agents/skill-admission.md` as the rule/procedure page; update `AGENTS.md`, `docs/AGENTS.md`, `docs/README.md`, `docs/skills-map.md`, `docs/ownership-matrix.tsv`.
- Add mutation tests for valid/invalid admissions, the full hook chain and threshold drift; run the suite when the checker or rule page changes.
- Exercise admission with a fixture; the real `harness-audit` skill and its scripts are a follow-up.

## Out of Scope

- No product behavior, product code, product tests or product specs change.
- No edits to the four existing `SKILL.md` files; they are grandfathered.
- No CI/CODEOWNERS, program-page semantic review, retirement/rename, or `.claude/commands|agents|settings` admission in this change.
- The actual `harness-audit` skill, scripts, rubric and program page are not part of this change.
