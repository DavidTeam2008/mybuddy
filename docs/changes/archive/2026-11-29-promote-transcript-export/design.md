# Change design: promote-transcript-export

> Status: archived
> Provenance: mybuddy@c3d21c3
> Archived: 2026-11-29
> Reason: merged into docs/specs/transcript-export.md
> Superseded by: ../../../specs/transcript-export.md
> Issue: #107
> Base: c3d21c3

## Decisions

1. Option A: Promote the existing imported spec in place with an ADDED delta — chosen because the behavior already exists and the imported requirements are already structured.
2. Option B: Rewrite the spec as a new capability file and leave the imported file as history — rejected because it would create a second export contract and break the single-home rule.

## Risks

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Delta restates implementation instead of observable behavior | Spec becomes a second architecture doc | Review each requirement against the user-visible export flow and `TranscriptExportService` tests |
| Imported spec is cited as current before archive | Readers treat the placeholder Purpose as a real contract | Keep `Status: imported` until the delta is merged in the final phase |
| Scenario IDs drift during review | Traceability to tests and tasks breaks | IDs are stable; edit wording only, never renumber |

## Verification

- `python3 -I tools/check-docs.py --root . --rules DOC009,DOC010` → no new findings.
- Manual cross-check: `TranscriptExportService` snapshot preparation, current-content selection, and retention cleanup match R1–R3/S1.1–S3.5.
- `rg -n 'func test|@Test' DuiyiTests DuiyiUITests` or the export test file → named coverage exists for the scenarios.

## Rollback

Delete `docs/changes/2026-11-29-promote-transcript-export/` and close #107 with a note. The imported spec body was not edited, so no spec rollback is needed.
