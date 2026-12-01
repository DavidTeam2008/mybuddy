# Session handoff

> Operational how-to. Trigger: starting or ending an agent/human work session in this repository.
> Reuses GitHub issues, changes, specs and research; it never creates a second state file or queue.

## Start

1. Check the worktree and branch: `git status --short --branch`, `git log -1 --oneline`.
2. Read the allowed queue: `gh issue list --state open`; read the claimed issue and its comments. The issue owns current state.
3. Follow the router: [`AGENTS.md`](../../AGENTS.md) → [`docs/README.md`](../README.md) → [`docs/AGENTS.md`](../AGENTS.md); read the nearest module `AGENTS.md` for the files you will touch.
4. Read the owner doc for the fact you need, not raw research or archived history. For an active change, read its `tasks.md`; the issue wins on state.
5. Claim work by issue assignment, not by editing a status table.

## During

- Prefer one active issue/change per session; use a git worktree when parallel work is unavoidable.
- Put raw logs, run bundles, screenshots and device artifacts in `.device-state/<topic>/`; commit only redacted conclusions and paths.
- Run the local gates before commit: `tools/check-static.sh`, `tools/lint.sh --changed`, `python3 -I tools/check-docs.py`. CI runs the docs/static/tooling/Semgrep gates on PRs.

## End

- Put the outcome and evidence on the issue: what changed, commands/run IDs, remaining blockers. Do not leave the next step only in chat.
- A behavior change updates its owning doc/spec in the same PR; a completed change is archived per [`archive-change.md`](archive-change.md).
- Leave a clean restart path: branch pushed, PR linked, issue state current, blockers named. A fresh session should not need this conversation.
- Do not create `PROGRESS.md`, `feature_list.json`, a status ledger or a second queue. Work is a GitHub issue; the plan is a change `tasks.md`.

## `.device-state` retention

- Layout is topic-based: `.device-state/fixture-runs/`, `.device-state/mic-ab/`, `.device-state/harness/`, `.device-state/sessions/` and other run evidence. It is not committed.
- Run `tools/device-state-gc.sh` for a dry-run. `--apply --keep N` keeps the newest N entries per topic; `--older-than DAYS` adds an age threshold.
- The GC only prunes known run topics under `.device-state/`; it never touches source, docs, research or `.device-state/doc-baseline/`.
- Policy: [`../evidence/README.md`](../evidence/README.md) §Raw retention.
