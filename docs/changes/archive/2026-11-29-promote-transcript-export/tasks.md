# Delivery Contract

> Status: archived
> Provenance: mybuddy@c3d21c3
> Archived: 2026-11-29
> Reason: merged into docs/specs/transcript-export.md
> Superseded by: ../../../specs/transcript-export.md
> Issue: #107
> Base: c3d21c3

- Change: 2026-11-29-promote-transcript-export
- Issue: #107
- Base: c3d21c3
- Scope allow: `docs/changes/2026-11-29-promote-transcript-export/`, `docs/changes/README.md`, `docs/specs/README.md`
- Scope deny: `docs/specs/transcript-export.md`, `Duiyi/`, `DuiyiTests/`
- Acceptance: A1=delta has R1–R3 and S1.1–S3.5 with GIVEN/WHEN/THEN; A2=code and tests cross-check the contract; A3=change is registered and the issue stays open
- Verify: `python3 -I tools/check-docs.py --root . --rules DOC009,DOC010`
- Evidence: `docs/specs/transcript-export.md`, `TranscriptExportService`, export tests
- Archive gate: all tasks checked + acceptance evidenced + delta merged + issue closable

## Tasks

### Task 1: Write the delta contract

- [ ] Task 1: Record the Purpose, three requirements and ten scenarios in the delta.

1. Add `## Purpose` and `## ADDED Requirements` to the delta.
   - Expected: R1–R3 each have `Requirement ID`, `SHALL`, and at least one scenario; S1.1–S3.5 total ten.
   - Files: `docs/changes/2026-11-29-promote-transcript-export/specs/transcript-export/spec.md`
   - Verify: `python3 -I tools/check-docs.py --root . --rules DOC010`
   - Covers: R1/S1.1/S1.2/S1.3/A1

### Task 2: Cross-check code and tests

- [ ] Task 2: Tie every requirement to the export implementation and its tests.

1. Read `TranscriptExportService` and the export tests; add the code/test pointers to the proposal or design.
   - Expected: R1 maps to snapshot identity, R2 to current content, R3 to retention cleanup; no behavior claim lacks a test or code owner.
   - Files: `docs/changes/2026-11-29-promote-transcript-export/proposal.md`, `design.md`
   - Verify: manual cross-check; `rg -n 'TranscriptExportService|snapshot|retention' Duiyi DuiyiTests`
   - Covers: R1/S1.1/R2/S2.1/R3/S3.1/A2

### Task 3: Register and verify the change

- [ ] Task 3: Register the active change and run the structure gates.

1. Add the seed change to `docs/changes/README.md` with issue #107.
   - Expected: the proposal has an inbound link and `DOC004`/`DOC010` stay clean.
   - Files: `docs/changes/README.md`
   - Verify: `python3 -I tools/check-docs.py --root . --rules DOC001,DOC004,DOC010`
   - Covers: R1/S1.1/A3

2. Confirm the issue remains open and the spec body is untouched.
   - Expected: `gh issue view 107 --json state --jq .state` returns `OPEN`; `git diff -- docs/specs/transcript-export.md` shows only the header.
   - Files: `docs/specs/transcript-export.md`
   - Verify: `gh issue view 107 --json state --jq .state`
   - Covers: R2/S2.1/A3
