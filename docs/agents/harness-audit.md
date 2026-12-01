# Harness audit

> Operational how-to. Trigger: assessing harness health, entropy, doc-code consistency or instruction navigation.
> The audit is read-only by default; the router and the `harness-audit` skill point here.

## Scope

- Reports the five harness subsystems (instructions, state, verification, scope, lifecycle) and five entropy axes (code, docs, tests, doc-code, instruction navigation).
- Deterministic metrics come from the repository and the existing gates; model judgment is recorded separately in the local report.
- The audit never edits product code, tests, docs, issues or the work queue. `--publish` is the only docs write and requires a clean tree.

## Commands

```bash
tools/harness/audit.sh --all
tools/harness/audit.sh --scope code
tools/harness/audit.sh --baseline .device-state/harness/<previous>/metrics.json
tools/harness/audit.sh --full      # explicit; also runs tools/test-unit.sh
tools/harness/audit.sh --publish   # opt-in; requires a clean tree
```

`--scope` accepts `all`, `instructions`, `code`, `docs`, `tests` and `doc-code`. The default is `all`; partial runs are diagnostic and are not comparable scorecards.

## Output

- Default: `.device-state/harness/<YYYY-MM-DD>-<sha>/metrics.json` and `report.md`.
- `--publish`: `docs/research/harness-evaluation-<YYYY-MM-DD>.md` plus a row in `docs/research/README.md`. It refuses a dirty tree, a missing research header or an absolute local path.
- Raw metrics stay in `.device-state/`; the audit never creates issues or commits.

## Metrics

| Scope | Deterministic evidence |
| --- | --- |
| instructions | Router/index lines and bytes, local link resolution, module `AGENTS.md` coverage and budget, skills/registry rows, release route and external-tool manifest presence. |
| code | Swift files/LOC by directory, largest files and func/type counts, banned imports, lint configs, architecture-gate wiring, warnings-as-errors, TODO/FIXME, xcstrings keys. |
| docs | Markdown counts by layer, largest pages, research header fields, spec budgets, archive manifest entries, open conflicts, checker JSON, absolute paths. |
| tests | `@Test`/`func test` counts, test files, largest tests, test:production LOC, CI workflows, test plan, coverage setting, wrappers. |
| doc-code | Checker DOC012/DOC013/DOC018 counts, manual probes, conflict count/expiry, unit/UI counts, banned imports. |

The checker is invoked with `--json`; the audit does not reimplement its rules.

## Scorecard and rubric

- Every dimension is graded 0–4. The anchors are: 0 missing, 1 ad-hoc, 2 documented/scripted but manual or incomplete, 3 deterministic gate covering the main path, 4 3 + drift detection/baseline/GC that new code cannot bypass.
- Numeric thresholds live only in [`tools/harness/rubric.json`](../../tools/harness/rubric.json); this page explains the anchors and does not repeat the numbers.
- Red lines (checker findings, static failure, absolute paths) are reported separately and are never averaged into a score.
- A grade is a trend signal, not a KPI; model judgment explains evidence but does not edit the deterministic grade.

## Baseline

`--baseline` compares the current grades with a previous `metrics.json`. The report shows per-dimension changes; treat a grade change as a prompt to inspect evidence, not as proof of quality movement.

## Skill

The thin skill at `.claude/skills/harness-audit/SKILL.md` points here and is admitted by SA1–SA8 in [`skill-admission.md`](skill-admission.md). The registry row is in [`skills-map.md`](../skills-map.md).

## Limits

- The six-task instruction walk, semantic doc-code review and benefit/cost ordering remain model judgment; v1 does not automate them.
- `--full` runs the unit wrapper only; it does not run UI, device or TTS/utterance verification.
- `--publish` is opt-in and redacts local paths; the published page is a snapshot, never current truth.
