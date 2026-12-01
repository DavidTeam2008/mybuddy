# AGENTS.md · docs/

> Trigger: read before adding, moving or editing anything under `docs/`.
> The index, read order and truth order live once in [`README.md`](README.md); the full ownership matrix lives once in [`ownership-matrix.tsv`](ownership-matrix.tsv). This page adds only directory rules.
> Project rules live in [`../AGENTS.md`](../AGENTS.md).

## 1. Where does this fact go?

| If the fact is... | Write it to | Do not put it in |
| --- | --- | --- |
| Product vocabulary or a term's meaning | [`../GLOSSARY.md`](../GLOSSARY.md) | specs, issues, research |
| A frozen choice with alternatives and acceptance impact | [`decisions.md`](decisions.md) as a new D# | `01`–`03`, roadmap, module `AGENTS.md` |
| Current user-observable behavior | [`01-product-design.md`](01-product-design.md) | module `AGENTS.md`, issues |
| Implementation mechanism or an invisible threshold | [`02-architecture.md`](02-architecture.md) | module `AGENTS.md` body, `01` |
| Framework choice or rejected alternative | [`03-tech-choices.md`](03-tech-choices.md) | `01`, issues |
| Theme/priority view (now/next/later) | [`04-roadmap.md`](04-roadmap.md) | issue status |
| A capability contract with scenarios | [`specs/<capability>.md`](specs/) | issue body, module `AGENTS.md` |
| A proposed behavior change | [`changes/<id>/`](changes/) | a second plan file |
| Work to do, in progress or done | a GitHub issue | roadmap status, research, `work-queue.md` |
| Durable answer to a research question | `research/<topic>-YYYY-MM-DD.md` | live docs, roadmap |
| One investigation, bug or root cause | `research/<topic>-YYYY-MM-DD.md` (record header) | live docs, a next-step table |
| Operational how-to | [`agents/<topic>.md`](agents/) | `01`/`02` |
| Test counts, verification matrix, device baseline | [`verification.md`](verification.md) | any other doc |
| Retired or superseded doc | [`archive/`](archive/) with a reason in its README | delete without trace |

## 2. Required headers

Fact-home docs only: `01`–`04`, `decisions.md`, `verification.md`, `research/startup-performance-case.md`, `GLOSSARY.md`, `specs/*.md`, `changes/**/*.md`, `research/*.md`, `archive/*.md`. Router, indexes and module `AGENTS.md` carry no status header; templates are examples and are exempt from the header rule.

- Fact home: `> Status: current | snapshot | draft | imported | superseded | archived` and `> Provenance: mybuddy@<sha>; parent@<sha>:<path>`; optional `> Verified: YYYY-MM-DD` and `> Known conflicts: #N`.
- Research: the same plus `> Date: YYYY-MM-DD`, `> Class: durable | snapshot`, `> Question: <one question>`, `> Confidence: confirmed | hypothesis | unverified`, `> Evidence: portable | local-only`.
- Change: the same plus `> Issue: #N` and `> Base: <sha>`; an active change is `draft`.
- Archive: `> Status: archived`, `> Archived: YYYY-MM-DD`, `> Reason:`, `> Superseded by:`.

## 3. Requirements rules (OpenSpec method, no CLI)

Spec:
- `# <capability> Specification`, a non-empty `## Purpose` (no `TBD` when current/draft), then `## Requirements`.
- Each `### Requirement: <name>` contains `Requirement ID: R#` and at least one `SHALL`.
- Each Requirement has at least one `#### Scenario: <name>` containing `Scenario ID: S#.#` and GIVEN / WHEN / THEN.
- IDs are stable and unique within the spec; do not renumber on edit. Write observable behavior, not implementation steps.

Change:
- `<changes/YYYY-MM-DD-slug/>` contains `proposal.md`, `design.md`, `tasks.md`, and `specs/<capability>/spec.md`.
- `proposal.md`: `## Why`, `## What Changes`, `## Out of Scope`, all non-empty.
- `design.md`: `## Decisions` (at least two alternatives, or “no alternative” plus reason), `## Risks`, `## Verification` (executable command or manual check), `## Rollback`.
- `tasks.md`: `# Delivery Contract` with Change, Issue, Base, Scope allow, Scope deny, Acceptance, Verify, Evidence, Archive gate; then 3–7 `### Task N:` blocks.
- Every task has exactly one task-level checkbox `- [ ] Task N: ...`; steps are numbered lists, never checkboxes. Every task names Files, Verify, Expected and Covers (`R#/S#/A#`). Every acceptance ID is covered by at least one task.
- Delta spec: `## ADDED Requirements`, `## MODIFIED Requirements`, `## REMOVED Requirements` (use only applicable sections); ADDED/MODIFIED carry full Requirement/Scenario structure, not a summary.

Archive:
1. All tasks checked or an explicit carried-over note; acceptance evidence exists; issue is closable.
2. Move to `<changes/archive/YYYY-MM-DD-slug/>`; add every file to `changes/archive/manifest.json` with its SHA-256; the directory is immutable afterwards.
3. Merge the delta into `specs/<capability>.md`; update `Status`, `Verified`, `Supersedes`; add a one-line changelog entry; close the issue.

## 3.1 to-spec checkpoint

- After `/to-spec` creates a behavior-change issue and before implementation, run `/record-change #N`.
- The issue is planning; `docs/changes/<id>/` is the plan; `docs/specs/<capability>.md` is the capability contract. Do not copy the issue body; link `Issue: #N`.
- A bug fix, operational task, or research question with no capability change does not get a change; update the owning live doc or research page instead.
- Procedure: [`agents/record-change.md`](agents/record-change.md).
- After every task and acceptance evidence is complete, run `/archive-change #N`; it archives the change and merges the delta, but does not commit or close the issue.

## 4. Evidence rules

- Evidence answers one question; it is not a plan. No owner/priority/next-step tables; queue role: [`work-queue.md`](work-queue.md).
- State the confidence layer in the header and in each conclusion: `confirmed` (reproduced or code-confirmed), `hypothesis` (plausible, untested), `unverified` (not run).
- A/B claims state fixture, build, interleaving, sample size, metric and limits; one sample is not causal. Single ASR/translation noise is never written as cause.
- Raw evidence goes to `.device-state/<topic>/`; commit only redacted conclusions, commands and paths. Retention: [`agents/session-handoff.md`](agents/session-handoff.md) and [`evidence/README.md`](evidence/README.md) §Raw retention.
- A record is complete only with: symptom, repro command, evidence path/run ID/commit/device, root-cause layers, excluded items, fix and rollback/flag, residual risk, do-not list.

## 5. Links, format and provenance

- Relative Markdown links only; no absolute local paths (`/Users/...`, `/home/...`); no line-number links (they drift).
- Cite code by type/function/constant; cite a commit by SHA. Unmarked SHAs must resolve in this repo; pre-extraction dates need `[parent]` or `parent@`.
- Do not restate a D# decision, default, threshold, test count or acceptance number outside its owning doc; link it.
- Never modify mattpocock or existing verification `.claude/skills/**/SKILL.md`; new project skills follow [`agents/skill-admission.md`](agents/skill-admission.md). Skills point at docs; docs do not copy skills.
- `diagrams/`, `images/`, `media/` follow the same ownership and provenance rules; no orphan assets.

## 6. New, moved, retired docs

- New: choose the layer, add the header, register in [`README.md`](README.md) or the layer README, then run the checker.
- Move: update every inbound link; keep a redirect stub only when immutable archived content names the old path. A permanent stub is recorded in [`archive/README.md`](archive/README.md). No content copy.
- Retire: move to `archive/`, add reason and `Superseded by` to [`archive/README.md`](archive/README.md), update inbound links.

## 7. Verification

- `python3 tools/check-docs.py` is the docs gate: links, anchors, backticked paths, TBD, orphans/registration, D refs, provenance, status headers, research headers, spec/change structure, code invariants, duplicate facts, conflict expiry, assets, spec/module budgets, queue discipline and stale tokens.
- The pre-commit hook runs `tools/check-static.sh`, `tools/lint.sh --staged`, then the strict checker, and blocks on new findings. `--warn-only` is only for local exploration; a docs change is done only when `python3 tools/check-docs.py` passes.
- A docs change is done when the checker passes and the owning doc/spec is updated in the same PR. A code-only PR that changes behavior is not done.
