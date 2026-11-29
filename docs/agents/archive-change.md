# Archive a completed change

> Operational how-to for `/archive-change <issue>`. Trigger: the user explicitly invokes it after all change tasks are checked and acceptance evidence exists.
> The invocation authorizes the archive file and spec changes. It does not authorize a commit, push, or issue closure; report the result and ask for those separately.

## Preconditions

Stop and report if any of these is false:

- the issue is open and its active change directory is under `docs/changes/<date>-<slug>/`;
- the change has `Issue: #N` and a delta under `specs/<capability>/spec.md`;
- every task is checked, or a carried-over note is explicit;
- acceptance evidence is recorded on the issue or in a linked evidence page;
- `python3 -I tools/check-docs.py --root .` passes before the move.

Do not archive a change with unchecked tasks, missing acceptance evidence, or an unresolved product conflict.

## Process

1. Resolve the issue number from the argument. Read the issue with `gh issue view <N> --json number,title,body,labels,state,url`; find its active change directory.
2. Check the task file for unchecked items (`- [ ]`). Any remaining unchecked task means stop; do not archive.
3. Confirm the acceptance evidence named by the change is present on the issue or in the linked evidence page. If it is missing, stop and list what is missing.
4. Move the directory to `docs/changes/archive/<date>-<slug>/` with `git mv`; verify the target does not already exist.
5. For every archived file, change `Status: draft` to `Status: archived` and add:
   - `Archived: <date>`
   - `Reason: merged into docs/specs/<capability>.md`
   - `Superseded by: ../../../specs/<capability>.md`
   Keep `Issue` and `Base`.
6. Merge the delta into `docs/specs/<capability>.md`:
   - apply ADDED/MODIFIED/REMOVED requirements and their scenarios;
   - set `Status: current`, `Verified: <date>`, and add a changelog row;
   - remove placeholders; do not leave the spec body as a plan.
7. Update the indexes:
   - remove the active change from `docs/changes/README.md`;
   - add the archived change to `docs/changes/archive/README.md`;
   - update the capability status in `docs/specs/README.md`.
8. Rebuild `docs/changes/archive/manifest.json` with SHA-256 for every file in the archived directory. The manifest must list every file; DOC011 fails on a missing, unlisted, or modified archive file.
9. Run:
   ```bash
   python3 -I tools/check-docs.py --root . --rules DOC001,DOC007,DOC009,DOC010,DOC011,DOC014,DOC019
   python3 -I tools/check-docs.py --root .
   ```
   Fix every finding before reporting.
10. Report the archived path, changed spec, manifest result, and remaining Git/issue actions. Do not commit, push, or close the issue in this step.

## Boundaries

- The invocation is the archive confirmation; it is not a commit or issue-close confirmation.
- Archive files are immutable after this step. To correct history, write a new change; do not edit an archived file.
- Do not edit product code or mattpocock/existing skill files.
- If the change is not ready, leave it active and report the exact missing evidence or unchecked task.
