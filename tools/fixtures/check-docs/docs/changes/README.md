# Changes

> Layer index. Map: [`../README.md`](../README.md); rules: [`../AGENTS.md`](../AGENTS.md).
> One change = one issue. Active changes are `draft`; archived changes are immutable.

## Lifecycle

proposal → design → tasks + delta → apply → archive. The Delivery Contract carries Change, Issue, Base, Scope allow, Scope deny, Acceptance, Verify, Evidence and Archive gate.

## Templates

| Template | Use |
| --- | --- |
| [`templates/spec.md`](templates/spec.md) | current capability spec |
| [`templates/proposal.md`](templates/proposal.md) | proposal |
| [`templates/design.md`](templates/design.md) | design |
| [`templates/tasks.md`](templates/tasks.md) | Delivery Contract + tasks |
| [`templates/delta-spec.md`](templates/delta-spec.md) | ADDED/MODIFIED/REMOVED delta |

## Archive

Completed changes move to [`archive/README.md`](archive/README.md) with a SHA-256 [`manifest.json`](archive/manifest.json); the delta is merged into [`../specs/`](../specs/) and the issue is closed. No CLI: `python3 tools/check-docs.py --rules DOC009,DOC010,DOC011`.
