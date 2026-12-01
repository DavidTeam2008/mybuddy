# Evidence layer

> Layer index. Docs map: [`../README.md`](../README.md); record rules: [`../AGENTS.md`](../AGENTS.md) §4.
> Evidence answers a question. It never states current behavior, never owns a queue item and never carries a next-step table.

## One directory, three kinds

| Kind | Lives in | Header | Use |
| --- | --- | --- | --- |
| Durable research | `docs/research/<topic>-YYYY-MM-DD.md` | `Status: snapshot`, `Class: durable`, `Date`, `Question`, `Confidence`, `Evidence` | An answer that still guides decisions: technology evaluation, A/B design/result, case study, decision audit |
| Investigation record | `docs/research/<topic>-YYYY-MM-DD.md` | `Status: snapshot` + record header (Date/Commit/Device, Symptom, Root cause, Excluded, Fix/rollback, Residual risk, Do-not) | One bug, incident or “not a bug / cannot reproduce” conclusion |
| Retired snapshot | `docs/archive/` | `Status: archived`, `Archived`, `Reason`, `Superseded by` | Superseded docs and frozen history; read-only |

There is no separate records directory: the repository rule is “root-cause records go to `docs/research/<topic>-YYYY-MM-DD.md` first”, and `Status` separates durable from point-in-time. The index is [`../research/README.md`](../research/README.md).

## Portable vs local-only

- `Evidence: portable` means a clean checkout can reproduce or verify the conclusion from committed inputs (commands, fixtures, code symbols).
- `Evidence: local-only` means the proof depends on a machine, device, run ID or artifact that is not in git (`local-evidence:<relative>` or `.device-state/<topic>/...`). It can support a decision, but it cannot be the only support for a claim marked `confirmed`.
- Raw logs, screenshots without a decision, run bundles and device artifacts stay in `.device-state/`; committed pages hold redacted conclusions, commands and paths.

## Confidence

- `confirmed`: reproduced on the named fixture/device or read directly in code at the named commit. Code-only evidence is written `code-confirmed`, with `runtime unverified` if the user-visible effect was not run.
- `hypothesis`: plausible, not tested; the page says what would test it.
- `unverified`: not run; never presented as a result.
- A/B claims state fixture, build, interleaving, sample size, metric and limits. One ASR/translation sample is random variation, not cause.

## Linking

- A live doc that uses evidence links the research page; the research page does not redefine the live fact.
- To propose work, open or link a GitHub issue; do not add an owner/priority/next-step table here.

## Raw retention

- `.device-state/` is uncommitted raw evidence; `.device-state/fixture-runs/`, `.device-state/mic-ab/`, `.device-state/harness/` and `.device-state/sessions/` are run topics.
- Dry-run `tools/device-state-gc.sh`; `--apply --keep N` keeps the newest N entries per topic, and `--older-than DAYS` adds an age threshold.
- The GC never touches source, docs, research or `.device-state/doc-baseline/`. Raw evidence is not portable proof; link the committed conclusion instead.
