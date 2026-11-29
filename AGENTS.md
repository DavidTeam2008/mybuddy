# MyBuddy — agent router

> **The only router.** Read this first.
> Detailed map: [`docs/README.md`](docs/README.md). Directory rules: [`docs/AGENTS.md`](docs/AGENTS.md).
> Vocabulary: [`GLOSSARY.md`](GLOSSARY.md). Build/test: [`README.md`](README.md).
> Code, tests and latest verification are the fact source; docs explain them. A doc-code conflict is a queue issue, not a second truth.

## What this repo is

Product-only extraction of MyBuddy (对译), an end-to-end on-device iOS real-time translation app.
No backend, no API key, no third-party dependencies; iPhone portrait only.
Frozen v1 scope and decisions: [`docs/decisions.md`](docs/decisions.md).

## Route by task

| I need to... | Read, in order |
| --- | --- |
| onboard in 10 questions | this file → [`docs/README.md`](docs/README.md#10-onboarding-questions) → [`docs/AGENTS.md`](docs/AGENTS.md) |
| build / test / run | [`README.md`](README.md) → [`docs/verification.md`](docs/verification.md) → [`docs/agents/device-testing.md`](docs/agents/device-testing.md) |
| change product behavior / requirements | [`docs/01-product-design.md`](docs/01-product-design.md) → [`docs/specs/README.md`](docs/specs/README.md) → [`docs/changes/README.md`](docs/changes/README.md) → run `/record-change #N` after `/to-spec` when behavior changes |
| change architecture | [`docs/02-architecture.md`](docs/02-architecture.md) → nearest module `AGENTS.md` |
| know why a choice was made | [`docs/03-tech-choices.md`](docs/03-tech-choices.md) → [`docs/decisions.md`](docs/decisions.md) |
| find / claim work | GitHub issues (`gh issue list --state open`) — the only queue; [`docs/04-roadmap.md`](docs/04-roadmap.md) is a now/next view |
| investigate a bug / research | [`docs/agents/device-testing.md`](docs/agents/device-testing.md) → [`docs/AGENTS.md`](docs/AGENTS.md) §4 → [`docs/research/README.md`](docs/research/README.md) → write `docs/research/<topic>-YYYY-MM-DD.md` |
| read pre-extraction history | [Provenance boundary](#provenance-boundary) below; parent repo is read-only |

## Five layers, one home each

| Layer | Only home | Must not be restated in |
| --- | --- | --- |
| Router | `AGENTS.md` → `docs/README.md` → `docs/AGENTS.md` | any other doc |
| Live truth | `docs/01`–`05`, `docs/decisions.md`, `GLOSSARY.md` | module `AGENTS.md`, issues |
| Requirements | `docs/specs/`, `docs/changes/` | issue bodies, module `AGENTS.md` |
| Evidence | `docs/research/`, `docs/archive/` | live docs, roadmap |
| Work queue | GitHub issues | roadmap, `docs/05`, change `tasks.md` |

The fact-by-fact ownership matrix is written once in [`docs/ownership-matrix.tsv`](docs/ownership-matrix.tsv) and summarized in [`docs/README.md`](docs/README.md); do not copy it here.
Module contracts: [`Duiyi/Features/AGENTS.md`](Duiyi/Features/AGENTS.md), [`Duiyi/Services/AGENTS.md`](Duiyi/Services/AGENTS.md), [`DuiyiTests/AGENTS.md`](DuiyiTests/AGENTS.md), [`DuiyiUITests/AGENTS.md`](DuiyiUITests/AGENTS.md) — incremental rules only; they link `docs/02`, never restate it.

## One work queue

GitHub issues in `DavidTeam2008/mybuddy` are the only queue: status, priority, assignment, blockers.
`docs/04-roadmap.md` is a now/next/later view that links open issues; `docs/05` is a historical snapshot, not a queue.
A change under `docs/changes/<id>/` is a plan attached to one issue; its `tasks.md` is not a queue.
Research or evidence may recommend work; they must not carry owner/status next steps — file an issue and link it.

## Provenance boundary

This is a product-only extraction; current-repo history starts at `6cb33b8` (2026-11-23).
Anything earlier — commits, dates, D-B*/D-AI*, OpenSpec history, `references/*`, harness — belongs to the parent
repo (sibling clone `../realtimeTranslatorOptimize`, or `$PARENT_REPO`, HEAD `4e23e69`) [parent] and must be marked `[parent]` with path/SHA.
Unmarked SHAs must resolve in this repo (`git cat-file -e <sha>^{commit}`). Never present parent facts as current facts.

## Hard rules

- One fact, one home. Link, do not copy. Decisions only by D number; explain once in `docs/decisions.md`.
- Known code-doc conflicts are registered once in [`docs/known-conflicts.md`](docs/known-conflicts.md); they are queue issues, not a second truth.
- Requirements borrow OpenSpec methodology (Purpose / SHALL / Scenario / IDs / change / archive); no OpenSpec CLI.
- A behavior change updates the owning doc/spec in the same PR; an investigation ends in a `docs/research/` file, not chat.
- An investigation record includes symptom/repro, evidence path/run ID/commit/device, root-cause layers, exclusions, fix/flag/rollback, residual risk, do-not list.
- Raw logs, device artifacts and run evidence stay in `.device-state/`; commit redacted conclusions and paths only.
- Label evidence `confirmed` / `hypothesis` / `unverified`; one ASR sample is not causal.
- `docs/archive/**` and `docs/changes/archive/**` are immutable; correct via a new change.
- Do not edit mattpocock or existing verification skills; only allowlisted project adapters (`record-change`, `archive-change`) may add SKILL.md.
- Run `python3 -I tools/check-docs.py` before commit; the pre-commit hook runs the strict checker and blocks on new findings.

## Skill pointers (mattpocock skills untouched)

| Skill | Works with |
| --- | --- |
| research / diagnosing-bugs | `docs/research/` |
| domain-modeling | `GLOSSARY.md` + `docs/decisions.md` |
| code-review / tdd | `docs/specs/` scenarios + `docs/AGENTS.md` |
| to-spec / implement-spec / record-change / archive-change | issue → `docs/changes/<id>/` → `docs/specs`; issue is planning, docs/specs is the contract |
| to-tickets / triage / wayfinder | GitHub issues + `docs/agents/triage-labels.md` |
| pr | link issue / spec / evidence in the PR body |
| writing-for-agents | this file + `docs/AGENTS.md` (budgets 78/150) |
| prototype | `.device-state/`; write-up in `docs/research/` |
