# Record a change from a to-spec issue

> Operational how-to for `/record-change <issue>`. Trigger: after `/to-spec` has created a behavior-change issue and before implementation starts.
> The issue is planning. `docs/changes/<id>/` is the plan. `docs/specs/<capability>.md` is the current capability contract. They are not interchangeable.

## When to run it

Run `/record-change #N` when all of these are true:

- the issue exists and is still open;
- the work changes a capability contract or needs a multi-session change plan;
- the issue has enough decisions to fill the change templates, or the missing decisions can be named explicitly.

Do **not** create a change for a pure bug fix, an operational task, a one-off cleanup, or research with no capability change. Update the owning live doc or research page instead, and say why no change was needed.

## Process

1. Resolve the issue number from the argument (`#N`, `N`, or a GitHub issue URL). If there is no argument, stop and ask for the issue number.
2. Read:
   - `AGENTS.md`, `docs/AGENTS.md`, `docs/changes/README.md`, `docs/specs/README.md`;
   - `docs/changes/templates/proposal.md`, `docs/changes/templates/design.md`, `docs/changes/templates/tasks.md`, `docs/changes/templates/delta-spec.md`;
   - the issue with `gh issue view <N> --json number,title,body,labels,state,url`.
3. Decide the capability name, the date (`date +%F`), the slug (kebab-case from the issue title), and the base (`git rev-parse --short HEAD`). Check that `docs/changes/<date>-<slug>/` does not already exist.
4. Create `proposal.md` from the issue's decisions:
   - `Status: draft`, `Provenance: mybuddy@<base>`, `Issue: #<N>`, `Base: <base>`;
   - `## Why`, `## What Changes`, `## Out of Scope`, each non-empty.
   - Do not copy the whole issue body. Link the issue and record only durable decisions.
5. Create `design.md`:
   - `## Decisions` with at least two named alternatives, or the exact phrase `无备选` and the reason;
   - `## Risks`, `## Verification` (executable command or manual check), `## Rollback`.
   - If the issue does not contain enough to make these real, stop and list the missing decisions; do not invent them.
6. Create `tasks.md`:
   - start with `# Delivery Contract` and the required fields (Change, Issue, Base, Scope allow, Scope deny, Acceptance, Verify, Evidence, Archive gate);
   - use 3–7 `### Task N:` blocks; each has exactly one `- [ ] Task N:` checkbox and names Files, Verify, Expected, Covers;
   - cover every `A#` acceptance ID.
   - When the issue has tickets/sub-issues, map each ticket to one task; do not copy ticket text wholesale.
7. Create the delta at `specs/<capability>/spec.md`:
   - use `## ADDED Requirements`, `## MODIFIED Requirements` or `## REMOVED Requirements` as applicable;
   - for ADDED/MODIFIED, write full `Requirement ID: R#`, `SHALL`, `Scenario ID: S#.#` and GIVEN/WHEN/THEN blocks.
   - If the work has no capability-contract change, do not create a change; go back to the live-doc/research path.
8. Register the active change in `docs/changes/README.md` with a link to its `proposal.md` and `#N`.
9. Run:
   ```bash
   python3 -I tools/check-docs.py --root . --rules DOC001,DOC004,DOC005,DOC007,DOC009,DOC010,DOC019
   python3 -I tools/check-docs.py --root .
   ```
   Fix every finding before reporting. The pre-commit hook is strict.
10. Report the issue link, created files, and any decisions that still need the user. Do not archive the change, close the issue, or edit product code.

## Boundaries

- Never put the capability contract in the issue body; the issue is the parent/planning reference.
- Never edit mattpocock or existing verification skills; this adapter is a project skill, not a fork of `to-spec`.
- Never archive in this step. Archive only after all tasks pass and acceptance evidence exists.
- A change directory without a real delta is worse than no change directory; stop rather than filling it with invented requirements.
