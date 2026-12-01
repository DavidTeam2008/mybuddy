# Delivery Contract

> Status: archived
> Provenance: mybuddy@3614b71
> Archived: 2026-12-01
> Reason: merged into docs/specs/skill-admission.md
> Superseded by: ../../../specs/skill-admission.md
> Issue: #120
> Base: 3614b71

- Change: 2026-12-01-skill-admission
- Issue: #120
- Base: 3614b71
- Scope allow: `docs/changes/2026-12-01-skill-admission/`, `docs/changes/README.md`, `docs/agents/skill-admission.md`, `docs/README.md`, `docs/ownership-matrix.tsv`, `docs/skills-map.md`, `docs/research/README.md`, `docs/research/harness-engineering-evaluation-2026-11-30.md`, `AGENTS.md`, `docs/AGENTS.md`, `tools/check-docs.py`, `tools/test-check-docs.py`, `tools/install-hooks.sh`, `.githooks/pre-commit`, `.githooks/pre-merge-commit`, `tools/test-tools.sh`, `.device-state/harness-engineering/`
- Scope deny: `Duiyi/`, `DuiyiTests/`, `DuiyiUITests/`, `.claude/skills/**`, `docs/01-product-design.md`, `docs/02-architecture.md`, `docs/03-tech-choices.md`, `docs/04-roadmap.md`, `docs/decisions.md`, `docs/specs/`
- Acceptance: A1=rule page SA1–SA8 is registered in docs/README and ownership-matrix, the active change is registered in docs/changes/README, and AGENTS/docs/AGENTS link it; A2=checker removes PROJECT_SKILLS, implements SA1–SA8 and LEGACY_SKILLS, valid fixtures pass and invalid variants fail; A3=mutation suite, real pre-commit/pre-merge-commit hook chain, staged/worktree guard and threshold-drift tests pass and run when the checker/rule page changes; A4=four legacy skills are unchanged and grandfathered, and no product code/spec changes
- Verify: `python3 -I tools/check-docs.py`; `python3 -I tools/test-check-docs.py`; `tools/test-tools.sh`; `git diff --check`
- Evidence: command output and temp-repo run logs under `.device-state/harness-engineering/`
- Archive gate: all tasks checked + acceptance evidenced + delta merged + issue closable

## Tasks

### Task 1: Add the admission rule page and its registrations

- [x] Task 1: Create the rule page and register it in the docs index and ownership matrix.

1. Write `docs/agents/skill-admission.md` with SA1–SA8, the canonical SKILL.md template, the canonical registry row, `LEGACY_SKILLS`, migration, non-goals and residual risks.
   - Expected: every SA ID has one deterministic predicate; the page avoids DOC022 sole-source vocabulary and links the owning docs.
   - Files: `docs/agents/skill-admission.md`
   - Verify: `python3 -I tools/check-docs.py --rules DOC004,DOC016,DOC022`
   - Covers: R1/S1.1/R2/S2.1/R3/S3.1/R4/S4.3/A1
2. Register the page in `docs/README.md` (Process row), add the ownership-matrix row (fact class, home, consumers, update trigger, checker H1), and register this active change in `docs/changes/README.md` with the issue link.
   - Expected: DOC004 has no orphan; the matrix names the rule page as the admission home; the change proposal has an inbound link.
   - Files: `docs/README.md`, `docs/ownership-matrix.tsv`, `docs/changes/README.md`
   - Verify: `python3 -I tools/check-docs.py`
   - Covers: R4/S4.3/A1
3. Replace the router sentences in `AGENTS.md` and `docs/AGENTS.md` §5 with a pointer to the rule page plus the third-party/mattpocock constraint.
   - Expected: no admission condition is restated outside the rule page; the router budget stays within 78/150.
   - Files: `AGENTS.md`, `docs/AGENTS.md`
   - Verify: `python3 -I tools/check-docs.py --rules DOC017,DOC022`
   - Covers: R4/S4.3/A1

### Task 2: Replace the fixed allowlist with SA1–SA8

- [x] Task 2: Rewrite the H1 guard with deny-by-default scope, index-only validation and the closed legacy list.

1. Delete `PROJECT_SKILLS`; add `LEGACY_SKILLS` with exactly `record-change`, `archive-change`, `verify-tts-text-fidelity`, `verify-utterance-identity`.
   - Expected: no per-skill admission path; the legacy list is used only for grandfathering.
   - Files: `tools/check-docs.py`
   - Verify: `rg -n "PROJECT_SKILLS|LEGACY_SKILLS" tools/check-docs.py`
   - Covers: R1/S1.3/R4/S4.2/R4/S4.4/A2
2. Parse staged `.claude/**` with `-c core.quotePath=false`, `-z`, `--no-renames`; require exact `A` and the SA1 path; fail closed on unparseable records; reject every other staged `.claude/` path.
   - Expected: `skill.md`, support files, `commands/agents/settings` and gitlinks fail `H1 SA1/SA2`; non-ASCII and quoted paths are not skipped.
   - Files: `tools/check-docs.py`
   - Verify: `python3 -I tools/check-docs.py --guard-skills` in the mutation fixtures
   - Covers: R1/S1.1/R1/S1.2/A2
3. Enforce SA3–SA6: index mode `100644` and non-empty blob; canonical frontmatter; body budget; single backticked `docs/agents/<kebab>.md` pointer.
   - Expected: symlinks/executables/intent-to-add, block scalars, unknown keys, over-budget bodies, Markdown links, external URLs and absolute paths fail with the matching SA ID.
   - Files: `tools/check-docs.py`
   - Verify: `python3 -I tools/check-docs.py --guard-skills` in the mutation fixtures
   - Covers: R1/S1.4/R2/S2.1/R2/S2.2/R2/S2.3/A2
4. Enforce SA7–SA8: same-commit program page (index A/M, `100644`, non-empty) and added registry row; standing check over every tracked skill and `(repo skill)` row; add H1 to the rule catalog/`--rules`; define exit codes and no baseline softening.
   - Expected: worktree-only/deleted/empty/symlink pages, stale rows, wrong-page rows and post-admission deletions fail `H1 SA7/SA8`; `--rules H1` diagnoses the same findings.
   - Files: `tools/check-docs.py`
   - Verify: `python3 -I tools/check-docs.py --rules H1` in the mutation fixtures
   - Covers: R3/S3.1/R3/S3.2/R3/S3.3/R4/S4.1/R4/S4.2/R4/S4.3/A2

### Task 3: Prove the admission rules and the hook chain

- [x] Task 3: Replace the two H1 tests with the admission mutation matrix and run the real hook chain.

1. Replace the old "example rejected / record-change accepted" cases with a valid fixture (SKILL.md + program page + registry row + docs/README registration) and each invalid variant.
   - Expected: the valid fixture passes `--guard-skills` and `.githooks/pre-commit`; every invalid variant exits 1 with its SA ID.
   - Files: `tools/test-check-docs.py`, `.githooks/pre-commit`, `tools/test-tools.sh`
   - Verify: `python3 -I tools/test-check-docs.py`
   - Covers: R1/S1.1–S1.4/R2/S2.1–S2.3/R3/S3.1–S3.3/R4/S4.1–S4.4/A3
2. Add hermetic temp-repo helpers (`GIT_CONFIG_GLOBAL=/dev/null`, explicit user/email, `core.autocrlf=false`, `diff.renames=false`, `git update-index` modes) and the threshold-drift test.
   - Expected: tests do not inherit global git config; the page's 20/1500/200/16384 numbers match the checker constants.
   - Files: `tools/test-check-docs.py`
   - Verify: `python3 -I tools/test-check-docs.py`
   - Covers: R2/S2.1/R2/S2.2/R4/S4.3/A3
3. Run the mutation suite from pre-commit when `tools/check-docs.py`, `tools/test-check-docs.py` or the rule page is staged; refuse a staged checker/test/rule page that differs from the worktree; add `pre-merge-commit` so clean non-fast-forward merges run the same guard.
   - Expected: a checker/rule-page change cannot commit without the suite; a clean merge cannot land an unadmitted `.claude/` path.
   - Files: `.githooks/pre-commit`, `.githooks/pre-merge-commit`, `tools/install-hooks.sh`, `tools/test-tools.sh`
   - Verify: `tools/test-tools.sh`; `tools/install-hooks.sh`
   - Covers: R4/S4.3/A3

### Task 4: Align the registry and grandfather the existing skills

- [x] Task 4: Update the skills map, confirm the four legacy skills are untouched, and run the full gates.

1. Update `docs/skills-map.md`: header/enforcement point to the rule page; `record-change` and `archive-change` rows name their `docs/agents/...` program pages; `verify-*` rows remain legacy.
   - Expected: the canonical row shape is visible; every `(repo skill)` row maps to a tracked skill.
   - Files: `docs/skills-map.md`
   - Verify: `python3 -I tools/check-docs.py`
   - Covers: R3/S3.1/R4/S4.2/A1/A4
2. Confirm no existing `SKILL.md` changed and record the test/checker evidence.
   - Expected: `git diff -- .claude/skills` is empty; `python3 -I tools/check-docs.py` and `python3 -I tools/test-check-docs.py` pass; evidence is linked from the issue.
   - Files: `.claude/skills/**`, `.device-state/harness-engineering/`
   - Verify: `git diff -- .claude/skills`; `python3 -I tools/check-docs.py`; `python3 -I tools/test-check-docs.py`
   - Covers: R4/S4.2/R4/S4.4/A4

### Task 5: Exercise the first admission with a fixture

- [x] Task 5: Prove a new skill is admitted without editing the checker constant.

1. In a temp repo, stage a new `SKILL.md`, its program page, the registry row and the docs/README registration; run the hook chain.
   - Expected: the commit passes with `PROJECT_SKILLS` absent and `LEGACY_SKILLS` unchanged; a second run with the same skill rejected variants fails.
   - Files: `.device-state/harness-engineering/`
   - Verify: `.githooks/pre-commit` in the temp repo; `python3 -I tools/test-check-docs.py`
   - Covers: R1/S1.1/R3/S3.1/R4/S4.4/A2/A3
