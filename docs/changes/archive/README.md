# Archived changes

> Immutable history. Archived changes are read-only; correct a mistake with a new change, never by editing an archive.

## Layout

- One directory per archived change: `YYYY-MM-DD-<change-id>/`.
- [`manifest.json`](manifest.json) maps every archived file to its SHA-256. The checker (DOC011) fails on a missing, unlisted or modified file.
- Archive only after: all tasks checked, acceptance evidence on the issue, user confirmation, and the delta merged into the owning spec.

## Archived changes

| Change | Issue | Superseded by |
| --- | --- | --- |
| [`2026-11-29-promote-transcript-export`](2026-11-29-promote-transcript-export/proposal.md) | #107 | [`../../specs/transcript-export.md`](../../specs/transcript-export.md) |
| [`2026-12-01-skill-admission`](2026-12-01-skill-admission/proposal.md) | #120 | [`../../specs/skill-admission.md`](../../specs/skill-admission.md) |

## Manifest shape

```json
{"version":1,"changes":{"YYYY-MM-DD-<id>":{"files":{"proposal.md":"<sha256>","design.md":"<sha256>","tasks.md":"<sha256>","specs/<capability>/spec.md":"<sha256>"}}}}
```

The manifest is written when the first change is archived; an empty `changes` object is valid before then. Changing an archived file requires a new change; do not “fix” history in place.
