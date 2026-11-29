# Documentation migration plan

> Status: archived
> Provenance: mybuddy@c3d21c3
> Archived: 2026-11-29
> Reason: all migration phases 0–5 are complete; retained as history
> Superseded by: [../AGENTS.md](../AGENTS.md) §6

> Execution plan for the docs migration. The design rationale and baseline evidence stay local under `.device-state/doc-baseline/`; this page is the committed plan.
> One phase = one revertible commit. Nothing moves until its replacement exists and is linked.

## Principles

- Router-first: `AGENTS.md` → [README.md](../README.md) → [AGENTS.md](../AGENTS.md) is the read order.
- One fact, one home: the matrix is [ownership-matrix.tsv](../ownership-matrix.tsv); no second copy.
- The checker is subordinate to the ownership matrix: a rule without a home is not added.
- The baseline is the rollback valve: known findings are suppressed, new blocking findings fail, each phase may only shrink the total.
- Product conflicts are registered only in [known-conflicts.md](../known-conflicts.md); the migration does not decide them.
- No `.claude/skills/**/SKILL.md` is edited; skills are mapped by pointer in [skills-map.md](../skills-map.md).

## Phase status

| Phase | State | Outcome |
| --- | --- | --- |
| 0 — tooling | done | checker, mutation suite, fixture and baseline are committed; `Localizable.xcstrings` was a separate commit |
| 1 — router/ownership/provenance | done | root router, docs map, directory rules, ownership matrix, provenance, verification and layer indexes |
| 2 — one queue | done | exactly the B1/B2 issues; 04 is a now/next/later view; 05 is a snapshot |
| 3 — requirements | done | three imported specs, one snapshot spec, and seeded change #107 |
| 4 — evidence/facts/conflicts | done | 21 research pages, case-study move, seven conflict issues #108–#114, facts/invariants clean |
| 5 — contract | done | stub removed, module rules shrunk, seed #107 archived, baseline 0, docs gate blocking |

## Phase 0 — tooling (done)

- `8a02628` records the code-referenced `Unavailable language` catalog key and drops the empty Xcode extraction key from the working tree.
- `906db28` adds [../tools/check-docs.py](../../tools/check-docs.py), [../tools/check-docs.sh](../../tools/check-docs.sh), [../tools/test-check-docs.py](../../tools/test-check-docs.py), [../tools/doc-facts.json](../../tools/doc-facts.json), the clean fixture, and [../tools/check-docs-baseline.json](../../tools/check-docs-baseline.json).
- No docs changed in Phase 0.
- Gate: 33/33 mutation cases; fixture 35 Markdown / 0 findings; repository baseline 407 findings suppressed / 0 new.

## Phase 1 — router, ownership and provenance (done)

Deliverables:

- root [../AGENTS.md](../../AGENTS.md), this map, directory rules, [ownership-matrix.tsv](../ownership-matrix.tsv);
- [work-queue.md](../work-queue.md), [provenance.md](../provenance.md), [known-conflicts.md](../known-conflicts.md), [skills-map.md](../skills-map.md), [verification.md](../verification.md), [invariants.tsv](../invariants.tsv);
- layer indexes: [specs/README.md](../specs/README.md), [research/README.md](../research/README.md), [changes/README.md](../changes/README.md), [evidence/README.md](../evidence/README.md), [archive/README.md](../archive/README.md);
- change templates and archive skeleton under [changes/](../changes/);
- `Status` / `Provenance` headers on `01`–`05`, [decisions.md](../decisions.md) and [../GLOSSARY.md](../../GLOSSARY.md);
- the seven broken `../../` links in the test `AGENTS.md` files and the hardcoded decision-range shortcut in [agents/domain.md](../agents/domain.md).

Gate:

```bash
test "$(wc -l < AGENTS.md)" -eq 78
test "$(wc -l < docs/README.md)" -le 150
python3 -I tools/check-docs.py --root . --rules DOC017
python3 -I tools/check-docs.py --root . --rules DOC001
python3 -I tools/check-docs.py --root . --rules DOC012
python3 -I tools/check-docs.py --root . --baseline tools/check-docs-baseline.json
```

The last command must exit 0 with fewer than 407 total findings and no added keys. Rollback is `git revert <phase1-sha>`; no existing doc moved, so no redirect stub is needed.

## Phase 2 — one queue

- Open only the B1/B2 set: 13 issues (#94–#106), five canonical triage labels, product/device work `ready-for-human`, executable work `ready-for-agent`.
- B3, B4 and the C## candidates are **not** filed; they remain in the frozen journal and the 05 snapshot as deferred evidence.
- Rewrite `04-roadmap.md` as a now/next/later view; every row links an issue. Freeze the old body under [archive/](../archive/) with `Status: archived`, `Archived`, `Reason`, `Superseded by` and a provenance header.
- Mark `05-architecture-backlog.md` `Status: snapshot`; new candidates enter through an issue, not a new row.
- Trim the unused PR-triage and wayfinder blocks from [agents/issue-tracker.md](../agents/issue-tracker.md); remove the maintenance note from [agents/triage-labels.md](../agents/triage-labels.md).

Gate: the open-issue title set equals the expected 13 titles exactly; `DOC001`, `DOC007` and `DOC019` are clean under the baseline; the strict checker total is lower than Phase 1; the frozen journal contains no live-status claim.

## Phase 3 — requirements layer (done)

- Add headers to the four existing specs: three imported from the parent, one snapshot from the handwritten design.
- Seed exactly one change, `promote-transcript-export`, attached to #107; its proposal, design, tasks and delta carry `Status: draft`, provenance, `Issue` and `Base`.
- The seed change adds the Purpose, requirement IDs and scenarios for transcript export; the other three specs stay untouched.
- Do not create a separate requirements directory; [specs/README.md](../specs/README.md) and [changes/README.md](../changes/README.md) are the only requirement homes.

Gate: `DOC009`, `DOC010` and `DOC011` are clean or baseline-only; the seed change is structurally complete; no `TBD` remains outside imported specs.

## Phase 4 — evidence, facts and conflicts (done)

- Add research headers (`Status: snapshot`, `Class: durable|snapshot`, `Date`, `Question`, `Confidence`, `Evidence`) to the pages listed in [research/README.md](../research/README.md).
- Move the startup case study into `../research/` with a one-phase redirect stub; update [provenance.md](../provenance.md) and the inbound link.
- Keep [doc-facts.json](../../tools/doc-facts.json) and [invariants.tsv](../invariants.tsv) in sync; every fact has one home and every conflict has one probe.
- File one issue per open conflict, replace the planned `P4` marker with `#N`, and add `Known conflicts: #N` to the claim home header.
- Register each conflict; do not fix the product behavior in this migration.

Gate: `DOC008`, `DOC012`, `DOC013`, `DOC014` and `DOC018` are clean or baseline-only; every open conflict has an issue and a review date; every research page is registered.

## Phase 5 — contract and enforcement (done)

- Delete redirect stubs and temporary compatibility aliases; no inbound link may point at a retired path.
- Shrink module `AGENTS.md` files to incremental rules plus links to [02-architecture.md](../02-architecture.md).
- Wire `python3 tools/check-docs.py --guard-skills` and the docs checker into `.githooks/pre-commit` after `check-static.sh`.
- Shrink the baseline to open-conflict entries only, or to an explicitly registered residual set. The target is zero new findings, not a permanently broad baseline.

Gate: the strict checker exits 0 (or only the registered residual/conflict set); the mutation suite is green; no inbound link points at a retired path; a staged `SKILL.md` is rejected.

## Baseline management

- A baseline key is `rule|path|message`; line numbers are excluded; advisory findings are included; counts are per occurrence.
- Before rewriting, copy the current file to `/tmp/baseline-before.json`; write the candidate to `/tmp/baseline-after.json`; diff with `Counter`.
- Added keys are forbidden. Removed keys are allowed and should be committed when a phase fixes them. A path move needs an explicit `APPROVED_MOVES` entry.
- The repository baseline was 407 entries at Phase 0. Phase 1 and later phases may only reduce it, except for an explicitly documented residual.

## Rollback

- Revert the phase commit; do not use `git reset --hard` and do not rewrite history.
- A phase that opens issues closes them with a comment on rollback; it does not delete them.
- A move is reverted before its redirect stub is deleted; a deleted stub is restored from the revert commit.

## Do not

- Do not create a separate requirements directory.
- Do not edit mattpocock or existing verification skills; project adapter skills are the only allowlisted additions.
- Do not fix the seven product conflicts in this migration.
- Do not file B3/B4/C## issues in Phase 2.
- Do not add a second queue, status table or next-step table outside GitHub issues.
