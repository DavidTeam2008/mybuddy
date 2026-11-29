# AGENTS.md · fixture docs/

> Directory rules. Index: [`README.md`](README.md); project rules: [`../AGENTS.md`](../AGENTS.md).

## Where facts go

| Fact | Home |
| --- | --- |
| Vocabulary | [`../GLOSSARY.md`](../GLOSSARY.md) |
| Frozen decision | [`decisions.md`](decisions.md) |
| User-visible behavior | [`01-product-design.md`](01-product-design.md) |
| Mechanism / invisible threshold | [`02-architecture.md`](02-architecture.md) |
| Tech choice | [`03-tech-choices.md`](03-tech-choices.md) |
| Theme view / acceptance | [`04-roadmap.md`](04-roadmap.md) |
| Candidate | [`05-architecture-backlog.md`](05-architecture-backlog.md) |
| Capability contract | [`specs/`](specs/) |
| Change | [`changes/`](changes/) |
| Evidence | [`research/`](research/) |
| Work state | GitHub issues |

## Headers

Fact homes carry `Status` + `Provenance`; research adds `Evidence`, `Date`, `Question`, `Confidence`; changes add `Issue` and `Base`; archive adds `Archived`, `Reason`, `Superseded by`. Router and indexes carry none.

## Requirements

- Current spec: non-TBD Purpose, `## Requirements`, Requirement ID R1 + SHALL, Scenario ID S1.1 + GIVEN/WHEN/THEN.
- Change: proposal (Why / What Changes / Out of Scope), design (Decisions / Risks / Verification / Rollback), tasks (Delivery Contract + 3–7 tasks + one checkbox each + Files/Verify/Expected/Covers), delta (ADDED/MODIFIED/REMOVED).
- Archive: all tasks checked, evidence attached, delta merged, SHA-256 manifest, immutable.

## Evidence

- One question per page; label confirmed / hypothesis / unverified; A/B states fixture, build, interleaving, sample size, metric, limits.
- Raw evidence lives in `.device-state/`; commit redacted conclusions and paths.
- No owner/priority/next-step tables; file an issue instead.

## Links and provenance

- Relative Markdown links only; no absolute local paths; cite code symbols, not line numbers.
- Unmarked SHAs must resolve here; inherited facts are `parent@<sha>`.
- Do not restate a fact outside its home.

## Verification

- `python3 tools/check-docs.py --root fixture` must exit 0 on the clean fixture.
- A docs change is done when the checker passes and the owning doc/spec is updated.
