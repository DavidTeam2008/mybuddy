# Change proposal: promote-transcript-export

> Status: archived
> Provenance: mybuddy@c3d21c3
> Archived: 2026-11-29
> Reason: merged into docs/specs/transcript-export.md
> Superseded by: ../../../specs/transcript-export.md
> Issue: #107
> Base: c3d21c3

## Why

`docs/specs/transcript-export.md` is imported from the parent repo and still has an unfinished Purpose, so it cannot answer "what is the current export contract?". The behavior already has a code owner and tests; the missing piece is a reviewed capability contract with stable requirement and scenario IDs.

## What Changes

- Add a real Purpose for transcript export.
- Record three requirements and ten scenarios covering snapshot identity, current content, and retention-safe cleanup.
- Cross-check the contract against `TranscriptExportService` and its tests.
- Keep the imported spec body unchanged until this change is archived; the delta is the plan, not a second current spec.

## Out of Scope

- No product-code or behavior change.
- No archive in this phase; the change stays `draft` until the final migration phase.
- No changes to navigation, language catalog, or manual-turn specs.
