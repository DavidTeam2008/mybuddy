# Fixture — agent router

> **The only router.** Read this first.
> Detailed map: [`docs/README.md`](docs/README.md). Directory rules: [`docs/AGENTS.md`](docs/AGENTS.md).
> Vocabulary: [`GLOSSARY.md`](GLOSSARY.md). Product entry: [`README.md`](README.md).
> Code and tests are the fact source; docs explain them. A doc-code conflict is a queue issue, not a second truth.

## What this repo is

A minimal fixture for the check-docs prototype. It is not the product repo; it mirrors the
layer layout, one code constant and one open conflict so the checker can be mutation-tested.

## Route by task

| I need to... | Read, in order |
| --- | --- |
| onboard | this file → [`docs/README.md`](docs/README.md) → [`docs/AGENTS.md`](docs/AGENTS.md) |
| build / test | [`README.md`](README.md) → [`docs/verification.md`](docs/verification.md) |
| change behavior | [`docs/01-product-design.md`](docs/01-product-design.md) → [`docs/specs/README.md`](docs/specs/README.md) → [`docs/changes/README.md`](docs/changes/README.md) |
| change architecture | [`docs/02-architecture.md`](docs/02-architecture.md) |
| find work | GitHub issues (`gh issue list --state open`) — the only queue; [`docs/04-roadmap.md`](docs/04-roadmap.md) is a view |
| record evidence | [`docs/research/README.md`](docs/research/README.md) → [`docs/evidence/README.md`](docs/evidence/README.md) |
| read history | [`docs/provenance.md`](docs/provenance.md) |

## Five layers, one home each

| Layer | Only home | Must not be restated in |
| --- | --- | --- |
| Router | `AGENTS.md` → `docs/README.md` → `docs/AGENTS.md` | any other doc |
| Live truth | `docs/01`–`05`, `docs/decisions.md`, `GLOSSARY.md` | module `AGENTS.md`, issues |
| Requirements | `docs/specs/`, `docs/changes/` | issue bodies |
| Evidence | `docs/research/`, `docs/archive/` | live docs, roadmap |
| Work queue | GitHub issues | roadmap, `docs/05`, change `tasks.md` |

The ownership matrix is [`docs/ownership-matrix.tsv`](docs/ownership-matrix.tsv); do not copy it here.

## One work queue

GitHub issues are the only queue; [`docs/work-queue.md`](docs/work-queue.md) records the boundary.
A change under `docs/changes/<id>/` is a plan attached to one issue; its `tasks.md` is not a queue.

## Provenance boundary

Current-repo history starts at `abc1234` (2026-11-29) in this fixture. Inherited facts must be written
`parent@<sha>` and are not verifiable here. Details: [`docs/provenance.md`](docs/provenance.md).

## Commands

- Docs: `python3 tools/check-docs.py --root fixture`

## Hard rules

- One fact, one home. Link, do not copy. Decisions only by D number.
- Requirements borrow OpenSpec methodology; no CLI.
- Run the checker before commit.
