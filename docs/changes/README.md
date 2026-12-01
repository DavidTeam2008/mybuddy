# Changes

> Layer index. Docs map: [`../README.md`](../README.md); rules: [`../AGENTS.md`](../AGENTS.md) §3.
> A change is a plan attached to exactly one GitHub issue. Queue/status role: [`../work-queue.md`](../work-queue.md); it is not a second spec home.

## Lifecycle

1. **Propose** — run `/record-change #N` after `/to-spec` (or create the directory manually); write `proposal.md` (Why / What Changes / Out of Scope). The issue is planning, not the spec home.
2. **Design** — `design.md` records Decisions (at least two alternatives, or an explicit “no alternative” plus reason), Risks, Verification and Rollback.
3. **Plan** — `tasks.md` starts with the Delivery Contract (Change, Issue, Base, Scope allow, Scope deny, Acceptance, Verify, Evidence, Archive gate), then 3–7 `### Task N` blocks, each with exactly one checkbox and Files / Verify / Expected / Covers.
4. **Delta** — `specs/<capability>/spec.md` holds `## ADDED Requirements`, `## MODIFIED Requirements`, `## REMOVED Requirements` (only the sections that apply). ADDED/MODIFIED repeat the full Requirement/Scenario structure.
5. **Apply** — implement the tasks; check each box only when its Verify passes; attach acceptance evidence to the issue.
6. **Archive** — all tasks checked, acceptance evidenced, user confirmed: run `/archive-change #N`; it moves the change to `archive/YYYY-MM-DD-<id>/`, records every file’s SHA-256 in [`archive/manifest.json`](archive/manifest.json), merges the delta into the capability spec, and updates the spec header and changelog. Commit and close the issue separately. Archive policy: [`archive/README.md`](archive/README.md).

## Directory shape

```text
docs/changes/
├── README.md
├── templates/           # copy, never edit in place
├── YYYY-MM-DD-slug/     # one active change per issue
│   ├── proposal.md
│   ├── design.md
│   ├── tasks.md
│   └── specs/<capability>/spec.md
└── archive/
    ├── README.md
    └── manifest.json
```

## Active changes

No active change. The skill-admission change is archived at [`archive/2026-12-01-skill-admission/proposal.md`](archive/2026-12-01-skill-admission/proposal.md) and merged into [`../specs/skill-admission.md`](../specs/skill-admission.md); the seeded promotion is archived at [`archive/2026-11-29-promote-transcript-export/proposal.md`](archive/2026-11-29-promote-transcript-export/proposal.md) and merged into [`../specs/transcript-export.md`](../specs/transcript-export.md).

## Templates

| Template | Use |
| --- | --- |
| [`templates/spec.md`](templates/spec.md) | current capability spec when promoting one |
| [`templates/proposal.md`](templates/proposal.md) | `proposal.md` |
| [`templates/design.md`](templates/design.md) | `design.md` |
| [`templates/tasks.md`](templates/tasks.md) | `tasks.md` with the Delivery Contract |
| [`templates/delta-spec.md`](templates/delta-spec.md) | `specs/<capability>/spec.md` delta |

Templates live only in `templates/`; there is no separate requirements compatibility directory.

## Rules

- No CLI: `python3 tools/check-docs.py --rules DOC009,DOC010,DOC011` is the validator. OpenSpec CLI remains a later A/B.
- `/record-change #N` records a `to-spec` issue in this directory; `/archive-change #N` archives a completed change and merges its delta. Both keep the capability contract in `docs/specs`.
- An active change is `Status: draft`; an archived change is `Status: archived` and immutable.
- A change never defines product truth by itself; after archive, the merged spec is the truth and the change is history.
- No checkboxes outside the task lines; steps are numbered lists.
