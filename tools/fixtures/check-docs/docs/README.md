# Fixture docs — detailed map

> **The only detailed index.** Router: [`../AGENTS.md`](../AGENTS.md). Rules: [`AGENTS.md`](AGENTS.md).
> Truth order: code/tests > `decisions.md` > `01`–`05` > `specs` > `research`/`archive`.
> New or moved docs must be registered here or in a layer README, or the checker fails.

## Onboarding questions

| # | Question | Answer |
| --- | --- | --- |
| 1 | What is the product? | [`../README.md`](../README.md) |
| 2 | What is frozen? | [`decisions.md`](decisions.md) |
| 3 | How do I test? | [`verification.md`](verification.md) |
| 4 | What behavior is current? | [`01-product-design.md`](01-product-design.md) |
| 5 | What is the architecture? | [`02-architecture.md`](02-architecture.md) |
| 6 | Where are requirements? | [`specs/README.md`](specs/README.md), [`changes/README.md`](changes/README.md) |
| 7 | What work is active? | GitHub issues (`gh issue list --state open`); [`work-queue.md`](work-queue.md) is policy |
| 8 | Where is evidence? | [`research/README.md`](research/README.md), [`evidence/README.md`](evidence/README.md) |
| 9 | Where is history? | [`provenance.md`](provenance.md) |
| 10 | What conflicts are known? | [`known-conflicts.md`](known-conflicts.md) |

## Catalog

| Document | Layer | Status |
| --- | --- | --- |
| [`AGENTS.md`](AGENTS.md) | rules | n/a |
| [`01-product-design.md`](01-product-design.md) | live truth | current |
| [`02-architecture.md`](02-architecture.md) | live truth | current |
| [`03-tech-choices.md`](03-tech-choices.md) | live truth | current |
| [`04-roadmap.md`](04-roadmap.md) | acceptance view | current |
| [`05-architecture-backlog.md`](05-architecture-backlog.md) | candidate ledger | snapshot |
| [`decisions.md`](decisions.md) | decisions | current |
| [`verification.md`](verification.md) | verification | current |
| [`work-queue.md`](work-queue.md) | queue policy | n/a |
| [`known-conflicts.md`](known-conflicts.md) | conflict register | n/a |
| [`provenance.md`](provenance.md) | provenance | n/a |
| [`specs/README.md`](specs/README.md) | requirements index | n/a |
| [`changes/README.md`](changes/README.md) | changes index | n/a |
| [`requirements/README.md`](requirements/README.md) | compatibility index | n/a |
| [`research/README.md`](research/README.md) | evidence index | n/a |
| [`evidence/README.md`](evidence/README.md) | evidence policy | n/a |
| [`archive/README.md`](archive/README.md) | archive index | n/a |

## Ownership

The fact-by-fact matrix is [`ownership-matrix.tsv`](ownership-matrix.tsv). Decision-frozen defaults live in `decisions.md`; invisible thresholds in `02`; user-visible behavior in `01`; counts in `verification.md`.

## Status headers

```text
> Status: current | snapshot | draft | imported | superseded | archived
> Provenance: mybuddy@<sha>; parent@<sha>:<path>
> Evidence: portable | local-only        # research only
> Known conflicts: #N                    # open conflict
```

## Requirements and evidence

- Specs: Purpose + SHALL + Scenario + R#/S#; changes: proposal/design/tasks/delta; archive with SHA-256. See [`specs/README.md`](specs/README.md).
- Evidence: durable vs snapshot in [`research/`](research/), policy in [`evidence/README.md`](evidence/README.md); raw logs stay in `.device-state/`.
- Retired docs go to [`archive/`](archive/); old links keep a three-line stub for one phase.

## Queue and provenance

- GitHub issues are the only queue; [`04-roadmap.md`](04-roadmap.md) is a now/next/later view; [`05`](05-architecture-backlog.md) is a ledger.
- Current history starts at `abc1234` (2026-11-29); inherited facts use `parent@<sha>`. Details: [`provenance.md`](provenance.md).
