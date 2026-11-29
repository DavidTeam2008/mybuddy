# Work queue: GitHub issues only

> **Exactly one queue.** GitHub issues in `DavidTeam2008/mybuddy`, created and read with the `gh` CLI.
> This file records the queue boundary and never lists work items. It is not a queue.

## The one queue

- `gh issue list --state open` is the only “what is active” query; `gh issue view <n>` is the only status read.
- Status, priority, assignee, blockers and sub-issues live on the issue. Label vocabulary: [`agents/triage-labels.md`](agents/triage-labels.md); commands: [`agents/issue-tracker.md`](agents/issue-tracker.md).
- `0 open` means no active work, not no history: `gh issue list --state all` returns the closed record.
- Work is claimed by issue assignment, never by editing a status table in a doc.

## Views and ledgers — never queues

| Artifact | Role | Never becomes |
| --- | --- | --- |
| [`04-roadmap.md`](04-roadmap.md) | now/next/later theme view with `#N` rows; the frozen journal is in [`archive/roadmap-journal-2026-11-29.md`](archive/roadmap-journal-2026-11-29.md) | a status ledger, run log or WER/A-B table |
| [`changes/<id>/tasks.md`](changes/) | execution checklist for exactly one issue | a cross-project plan or second state source |
| [`research/`](research/) and [`evidence/`](evidence/) | evidence and recommendations | an owner/priority/next-step table |
| This file | queue policy and artifact roles | a table of W-### items |

## How issues and changes link

- A change is created from one issue; its `tasks.md` Delivery Contract carries `Issue: #N`. The issue owns state; the change owns the plan.
- A roadmap now/next row carries `#N`; when issue state and the row disagree, the issue wins and the row is fixed.
- Research recommends work by opening or linking an issue, not by maintaining a next-step list.
- Closing a change: acceptance evidence on the issue, delta merged into the spec, change archived, then the issue is closed.
- A C## candidate is promoted only by opening an issue; a candidate with no issue is not “next”.
