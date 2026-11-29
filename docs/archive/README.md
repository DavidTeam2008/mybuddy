# Archive

> Layer index. Docs map: [`../README.md`](../README.md); rules: [`../AGENTS.md`](../AGENTS.md) §6.
> Retired documents are moved here, never deleted. Archived material is read-only history, not current truth.

## Policy

- **Retire, do not delete.** A superseded or retired doc moves here with `> Status: archived`, `> Archived: YYYY-MM-DD`, `> Reason:` and `> Superseded by:`.
- **Old links must work.** Before a path is retired or a doc moves, every inbound link is updated. A moved doc leaves a three-line redirect stub at the old path for one migration phase:

  ```text
  > Moved to [new path](...). This stub is removed after migration.
  ```

  The stub contains no copied content; it is deleted in Phase 5 once no inbound link remains.
- **No silent deletion.** Removing a file without a stub or an archive entry is a review failure.
- **Archive is immutable.** To correct a mistake, write a new document and mark the old one `Superseded by`.

## Retired registry

| Path | Archived | Reason | Superseded by |
| --- | --- | --- | --- |
| [`roadmap-journal-2026-11-29.md`](roadmap-journal-2026-11-29.md) | 2026-11-29 | Phase 2 replaced the live roadmap with a GitHub-issue view | [`../04-roadmap.md`](../04-roadmap.md) |

## Planned later entries

These moves are designed but **not executed** yet (see [`../migration-plan.md`](../migration-plan.md)):

- Superseded UI-audit snapshots, if Phase 4 decides a newer audit replaces one; each keeps its `Superseded by` link.
- Old paths of moved docs (for example the startup case study) keep a stub for one phase before the stub itself is removed in Phase 5.
