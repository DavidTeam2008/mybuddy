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
| (none yet) | — | The current archive is empty. The first entries arrive in migration Phase 2/4. | — |

## Planned first entries

These moves are designed but **not executed** yet (see [`../migration-plan.md`](../migration-plan.md)):

- `<docs/archive/roadmap-journal-2026-11-29.md>` — the frozen pre-migration body of `docs/04-roadmap.md` after Phase 2 rewrites 04 as a now/next/later view.
- Superseded UI-audit snapshots, if Phase 4 decides a newer audit replaces one; each keeps its `Superseded by` link.
- Old paths of moved docs (for example the startup case study) keep a stub for one phase before the stub itself is removed in Phase 5.
