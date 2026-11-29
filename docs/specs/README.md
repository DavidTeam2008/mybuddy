# Capability specs

> Layer index. The docs map is [`../README.md`](../README.md); rules are [`../AGENTS.md`](../AGENTS.md) §3.
> A spec is the sole home of an R#/S# capability contract. It is not a plan, an issue body or a task list.

## Current and imported specs

| Capability | File | Migration status | Purpose state | Promotion order |
| --- | --- | --- | --- | --- |
| Edge-swipe navigation | [`navigation.md`](navigation.md) | imported (parent repo, byte-identical) | `TBD` placeholder; behavior matches `EdgeSwipeBackPolicy` | 2 |
| Language catalog | [`language-catalog.md`](language-catalog.md) | imported (parent repo, byte-identical) | `TBD` placeholder; requirement 3 conflicts with the capability-gate conflict | 3 (blocked until the gate is resolved) |
| Transcript export | [`transcript-export.md`](transcript-export.md) | imported (parent repo, byte-identical) | `TBD` placeholder; seed change #107 carries the promoted Purpose | 1 |
| Face-to-face manual turn | [`conversation-manual-turn.md`](conversation-manual-turn.md) | snapshot (hand-written design, not an R/S contract) | no `## Requirements` yet | 4 (after device verification) |

The status column is the migration classification from the baseline inventory; the three imported specs are byte-identical to their parent copies. Their headers record `Status: imported`; the handwritten manual-turn page is `Status: snapshot`. None of these files is current truth yet, and a `TBD` Purpose is allowed **only** while the status is `imported`.

## Promotion rule

- Promoting one spec is one change under [`../changes/`](../changes/) with a delta spec, a code cross-check, and the matching test links. Never promote all specs in one edit.
- A promoted spec becomes `Status: current`, gets a real Purpose, stable R#/S#, at least one scenario per requirement, and `Verified: YYYY-MM-DD`.
- `imported` may keep a `TBD` Purpose but cannot be used as the answer to “what is the current contract”. `snapshot` keeps its historical structure and is evidence, not a contract.
- An unresolved conflict in [`../known-conflicts.md`](../known-conflicts.md) blocks promotion of the affected capability.

## Spec template

New or promoted specs start from [`../changes/templates/spec.md`](../changes/templates/spec.md). Templates are never a second home.
