# MyBuddy docs — detailed map

> **The only detailed index.** Root router: [`../AGENTS.md`](../AGENTS.md). Directory rules: [`AGENTS.md`](AGENTS.md).
> Truth order: code/tests and latest verification > `decisions.md` (D#) > `01`–`05` live truth > `specs` contracts > `research`/`archive`.
> Every doc is reachable from this page or its layer README. New or moved docs must be registered here or in that layer README, or `python3 tools/check-docs.py` fails.

## 10 onboarding questions

| # | Question | One-hop answer |
| --- | --- | --- |
| 1 | What is this product and what is out of scope? | [`../README.md`](../README.md) Product; [`01-product-design.md`](01-product-design.md) §1; non-goals in [`decisions.md`](decisions.md)「非目标」 |
| 2 | What is frozen in v1? | [`decisions.md`](decisions.md) D-series +「v1 冻结口径」 |
| 3 | How do I build, test and run? | [`../README.md`](../README.md) Build and test; [`verification.md`](verification.md) |
| 4 | How do I verify on simulator or device? | [`verification.md`](verification.md) matrix; [`agents/device-testing.md`](agents/device-testing.md) |
| 5 | What is the current product behavior? | [`01-product-design.md`](01-product-design.md); current capability contracts in [`specs/README.md`](specs/README.md) |
| 6 | What is the current architecture and module contract? | [`02-architecture.md`](02-architecture.md); incremental rules in the nearest module `AGENTS.md` |
| 7 | Where are requirements, and what state are they in? | [`specs/README.md`](specs/README.md) (current/imported) and [`changes/README.md`](changes/README.md) (proposed/archived) |
| 8 | What work is active or next, and how do I claim it? | `gh issue list --state open` — the only queue; [`work-queue.md`](work-queue.md) records the boundary; [`04-roadmap.md`](04-roadmap.md) is the current roadmap and migration journal |
| 9 | Where is evidence, and how do I record an investigation? | [`research/README.md`](research/README.md); [`evidence/README.md`](evidence/README.md); rule in [`AGENTS.md`](AGENTS.md) §4 |
| 10 | What history is outside this repo, and how do I verify it? | [`provenance.md`](provenance.md); parent repo path + `parent@4e23e69` |

## Document layers

| Layer | Files | Owner / update trigger |
| --- | --- | --- |
| Router | [`../AGENTS.md`](../AGENTS.md), this file, [`AGENTS.md`](AGENTS.md) | only when routes or rules change |
| Live truth | [`01-product-design.md`](01-product-design.md), [`02-architecture.md`](02-architecture.md), [`03-tech-choices.md`](03-tech-choices.md), [`04-roadmap.md`](04-roadmap.md), [`decisions.md`](decisions.md), [`../GLOSSARY.md`](../GLOSSARY.md); [`05-architecture-backlog.md`](05-architecture-backlog.md) is a historical snapshot | behavior/architecture/decision changes |
| Requirements | [`specs/README.md`](specs/README.md), [`changes/README.md`](changes/README.md) | behavior change or archive |
| Evidence | [`research/README.md`](research/README.md), [`evidence/README.md`](evidence/README.md), [`archive/README.md`](archive/README.md), [`startup-performance-case.md`](research/startup-performance-case.md) | new evidence; never as current truth |
| Verification | [`verification.md`](verification.md), [`invariants.tsv`](invariants.tsv) | test, device or measurement changes |
| Process | [`agents/device-testing.md`](agents/device-testing.md), [`agents/domain.md`](agents/domain.md), [`agents/issue-tracker.md`](agents/issue-tracker.md), [`agents/triage-labels.md`](agents/triage-labels.md), [`agents/record-change.md`](agents/record-change.md), [`agents/archive-change.md`](agents/archive-change.md), [`work-queue.md`](work-queue.md), [`provenance.md`](provenance.md), [`known-conflicts.md`](known-conflicts.md), [`skills-map.md`](skills-map.md), [`migration-plan.md`](migration-plan.md) | workflow or tooling changes |
| Assets | [`diagrams/`](diagrams/), [`images/`](images/), [`media/README.md`](media/README.md) | visual or media changes; same ownership rules |

## Ownership matrix

The fact-by-fact matrix — fact class, sole home, allowed consumers, update trigger and the checker rule that enforces it — is written once in [`ownership-matrix.tsv`](ownership-matrix.tsv). Do not copy it here or into any other doc.

Disambiguation before you write:
- A default or cap frozen by a D decision is owned by `decisions.md`; other docs cite `D#` and do not repeat the literal value.
- An implementation threshold that users cannot see is owned by `02-architecture.md`.
- User-visible behavior without a D decision is owned by `01-product-design.md`.
- A spec or change may restate a boundary only with a `D#` trace (for example “per D7”); snapshot/imported evidence may record historical values but must not claim current truth.

## Status and provenance headers

Fact-home documents start with a blockquote header; router, indexes and module `AGENTS.md` do not. Templates are examples and are exempt from the header rule.

```text
> Status: current | snapshot | draft | imported | superseded | archived
> Provenance: mybuddy@<sha>; parent@<sha>:<path> for inherited facts
> Verified: YYYY-MM-DD                    # optional, recommended for current
> Evidence: portable | local-only         # research only
> Known conflicts: #N                     # when an open conflict is filed
```

- `current`: valid truth; `TBD`/`TODO`/`待定`/`待补充`/`占位` forbidden.
- `snapshot`: a point-in-time record; may preserve the wording of that moment.
- `draft`: active change; placeholders forbidden.
- `imported`: extracted from the parent repo and not yet promoted; may keep a `TBD` Purpose but is never current truth.
- `superseded`: replaced; kept for history. `archived`: immutable, read-only.

## Requirements lifecycle (OpenSpec method, no CLI)

- `specs/<capability>.md` = current capability truth. A `current`/`draft` spec needs a non-TBD Purpose, `## Requirements`, one `Requirement ID: R#` + `SHALL` per requirement, and at least one `#### Scenario:` with `Scenario ID: S#.#` + GIVEN/WHEN/THEN. IDs are stable within the spec.
- `<changes/YYYY-MM-DD-slug/>` = one proposed behavior change: `proposal.md` (Why / What Changes / Out of Scope), `design.md` (Decisions with ≥2 alternatives or an explicit “no alternative” + reason / Risks / Verification / Rollback), `tasks.md` (Delivery Contract + 3–7 `### Task N`, exactly one task-level checkbox each, Files/Verify/Expected/Covers), and `specs/<capability>/spec.md` with an ADDED/MODIFIED/REMOVED delta. Templates: [`changes/templates/`](changes/templates/).
- One change attaches to one GitHub issue (`Issue: #N` in the Delivery Contract). Its `tasks.md` is a checklist, not a queue.
- Archive: all tasks checked + acceptance evidence + user confirmation → move to `changes/archive/YYYY-MM-DD-<id>/`, record SHA-256 in [`changes/archive/manifest.json`](changes/archive/manifest.json), merge the delta into the spec, update `Status`/`Verified`, close the issue. Archived files are immutable.
- No OpenSpec CLI in v1; `tools/check-docs.py` rules DOC009/DOC010/DOC011 enforce the same structure. CLI adoption is a later A/B.
- There is no separate requirements directory: `docs/specs/` and `docs/changes/` are the only requirement homes.

## Evidence rules

- One evidence home: `docs/research/`, with `Status: snapshot` plus `Class: durable | snapshot` and `Evidence: portable | local-only`; investigations use the same directory and a record header. Policy: [`evidence/README.md`](evidence/README.md).
- Raw logs, run bundles, device artifacts and screenshots without a decision stay in `.device-state/<topic>/`; committed files hold redacted conclusions, commands and paths.
- Each conclusion is labelled `confirmed` / `hypothesis` / `unverified`. A/B claims state fixture, build, interleaving, sample size, metric and limits; one ASR sample is not causal.
- Research recommends work by filing and linking an issue; it never carries an owner/priority/next-step table.
- Retired documents move to [`archive/README.md`](archive/README.md) with a reason, never disappear silently.

## One work queue

`DavidTeam2008/mybuddy` GitHub issues are the only queue; [`work-queue.md`](work-queue.md) records the boundary and is not itself a queue.
- `04-roadmap.md` is a now/next/later view that links open issues and owns no status; the pre-migration journal is frozen under [`archive/roadmap-journal-2026-11-29.md`](archive/roadmap-journal-2026-11-29.md).
- `05-architecture-backlog.md` is a candidate ledger (C##): idea, evidence, promotion link; it owns no status.
- `changes/<id>/tasks.md` is the execution checklist for exactly one issue.
- `research/` and `evidence/` may recommend work; file an issue instead of adding a next-step table.

## Provenance boundary

Current-repo history starts at `6cb33b8` (2026-11-23, product-only extraction). The parent repo
(sibling clone `../realtimeTranslatorOptimize`, or `$PARENT_REPO`, HEAD `4e23e69`) [parent] owns pre-extraction history,
parent-only decisions (D-B*/D-AI*), OpenSpec history, `references/*` and harness material.
- Pre-extraction dates, parent-only commits, decisions and paths must be marked `[parent]` or written `parent@<sha>:<path>`.
- Unmarked SHAs must resolve in this repo; absolute local paths are forbidden in tracked docs.
- Parent material is read-only context, never current truth. Details and the known unannotated dates: [`provenance.md`](provenance.md).

## Known code-doc conflicts

The register of unresolved code-vs-doc claims (D6 digest, TTS queue, manual default, assistive TTS, interpretation auto-start, capability gate, delete-task export snapshot) is [`known-conflicts.md`](known-conflicts.md). It labels each row `code-confirmed` or `hypothesis`; it is a register, not a second truth. Until the migration files issues, each row carries a planned tracker marker.

## Skills → doc home

The full map is [`skills-map.md`](skills-map.md). Short form: research/diagnosing-bugs → `research/`; domain-modeling → `GLOSSARY.md` + `decisions.md`; code-review/tdd → `specs/` + `AGENTS.md`; to-spec/implement-spec/record-change/archive-change → `changes/`; to-tickets/triage/wayfinder → GitHub issues; pr → issue/spec links; writing-for-agents → this file + `AGENTS.md`; codebase-design → `02`; prototype → `.device-state/`. Mattpocock and existing verification skills are untouched; the project adapters are allowlisted.

## Assets

Every asset is referenced by a doc or registered here. The checker (DOC015) accepts either; the globs below are the owner registry, and each asset keeps the same ownership and provenance rules.

| Owner | Assets |
| --- | --- |
| [`02-architecture.md`](02-architecture.md) | `docs/diagrams/*.svg` |
| [`../README.md`](../README.md) and [`01-product-design.md`](01-product-design.md) | `docs/images/*.png` |
| [`verification.md`](verification.md) | `docs/media/*` |
| the sibling research page | `docs/research/*/*.png` |

## Read budget and do-not-read

- Start with the router + this page (~210 lines). Then read at most two documents from the route table; open `02` by section, not linearly.
- Do not read `04-roadmap.md` linearly: it is a now/next/later view; use the issue table.
- Do not read raw research evidence as current behavior; read the live doc first, then the research page that names it.
- Do not read `changes/archive/`, `archive/`, `media/` or SVG sources unless the task is about that history or asset.
- Do not use an issue body, a change `tasks.md`, or a research page as a spec home.

## Maintenance

- New doc: choose the layer, add the header, register it here or in the layer README, then run the checker.
- One fact, one home; if a second doc needs the fact, link the home. No “see also” copies.
- Line budgets: root `AGENTS.md` ≤ 78 (exact in Phase 1); this file ≤ 150; a spec ≤ 200; a change ≤ 4 files plus a delta.
- Retire, do not delete: move to `archive/`, record reason and `Superseded by`, update inbound links.
