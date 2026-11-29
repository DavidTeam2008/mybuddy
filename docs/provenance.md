# Provenance boundary

> Status: current
> Provenance: mybuddy@c3d21c3; parent@4e23e69:docs/decisions.md
> This page is the sole home of the repo-history boundary. Router and `docs/README.md` summarize; no other doc restates it.

## Two repositories, one project

| Item | Current repo `mybuddy` | Parent repo `realtimeTranslatorOptimize` |
| --- | --- | --- |
| Root commit | `6cb33b8` (2026-11-23, extract Duiyi app v1.1.0) | `285e53c` (2026-08-28) [parent] |
| Head at baseline | `c3d21c3` (2026-11-29) | `4e23e69` (2026-11-19) [parent] |
| History window | 2026-11-23..2026-11-29 | 2026-08-28..2026-11-19 [parent] |
| Contents | product-only app, tests, docs, diagrams, skills | pre-extraction history, D-B*/D-AI*, OpenSpec history, `references/*`, harness |

- The parent is the sibling clone `../realtimeTranslatorOptimize`, or the path in `$PARENT_REPO`; it is read-only context.
- `parent@4e23e69` is the parent HEAD at design time. The `v1.1.0` tag is the extraction snapshot and is **9 commits behind** that HEAD; never write “parent HEAD v1.1.0”.
- Parent-only commits referenced by the startup case study: `64c70d7` (2026-09-23), `a24038d`, `1b2206d` (2026-09-24) [parent]. They exist in the parent repo, not here.
- `37f0a50` (P1-1 code review fixes, 2026-11-24) exists in **this** repo; `04` and `05` references to it are valid and must not be “fixed” as dangling.

## Rules

- A fact from the parent must be written `parent@<sha>:<path>` or `parent@<sha>`; prose may use `[parent]`. It is never current truth.
- An unmarked 7–40 hex SHA must resolve in this repo: `git cat-file -e <sha>^{commit}`.
- A date before 2026-11-23 in a living doc must carry `[parent]` or `parent@` on the same line.
- Absolute local paths (`/Users/...`, `/home/...`, drive letters) must not appear in tracked docs. Local evidence lives under `.device-state/` and is written `local-evidence:<relative>` or `.device-state/<topic>/...`; it is never portable proof.
- D-B*/D-AI* are parent governance decisions. `docs/decisions.md` keeps only a one-line pointer to `parent@4e23e69:docs/decisions.md`; if one still constrains product behavior, promote it to a new D# instead of redefining it silently.
- Do not copy parent harness material, L0/L1/L2, receipts, `delivery_check` or `evidence_chain` unless a new D# adopts it.

## Known unannotated references (migration debt)

These living-doc dates predate the extraction and currently lack `[parent]`; the checker’s DOC008 flags them and Phase 1/4 annotates or retires them:

| Document | Reference | Correct annotation |
| --- | --- | --- |
| [`04-roadmap.md`](04-roadmap.md) | 2026-11-02 consolidation [parent], 2026-11-17 export race [parent] | `[parent]` |
| [`05-architecture-backlog.md`](05-architecture-backlog.md) | 2026-11-02 retirement [parent] | `[parent]` |
| [`case-startup-performance.md`](case-startup-performance.md) | 2026-09-24 commit context [parent] + `64c70d7`/`a24038d`/`1b2206d` | `parent@<sha>` |

## Verification

`python3 tools/check-docs.py --rules DOC008` checks SHAs, pre-extraction dates and absolute paths. Mutation cases live in [`../tools/test-check-docs.py`](../tools/test-check-docs.py): an unresolvable SHA, an unmarked pre-extraction date and a machine absolute path must each fail.
