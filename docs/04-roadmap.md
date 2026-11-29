# 04 当前问题与优化路线

> Status: current
> Provenance: mybuddy@c3d21c3
> This page is a now/next view of GitHub issues. Status, priority, assignment and blockers live on the issue; this page owns no status.
> The pre-migration journal is frozen at [`archive/roadmap-journal-2026-11-29.md`](archive/roadmap-journal-2026-11-29.md).

## Now

| Theme | Issue | Why now |
| --- | --- | --- |
| Wave 1 真机验收 | #94 | Wave 1 data integrity is merged; the iPhone 13 checklist is the remaining acceptance gate |
| P0-4 finalize/drain | #95 | Stop/reset/new-task finalization and consumer drain are implemented; device timing is unverified |
| P0-5 trusted locale | #96 | Single-language trusted-locale fallback is implemented; device failure behavior is unverified |
| P0-1 outbound 无损队列 | #97 | The bounded outbound queue is implemented; burst/final ordering needs device evidence |
| P1-2 preview | #98 | Stable-unit preview is implemented; flicker and final replacement need device evidence |
| P0-6a 结束回填 | #99 | Late-final backfill is implemented; end/new-task races need device evidence |
| P1-1 range-aware 复测 | #100 | Range-aware assembly changed after the last device pass; retest with the current default |
| 面对面手动换手真机验证 | #101 | Manual turn-taking is the default; switch latency and first-word behavior need device evidence |

## Next

| Theme | Issue | Why next |
| --- | --- | --- |
| P1-4a 诊断回放 | #102 | Per-task diagnostics exist; replay and field validation are needed before more ASR conclusions |
| P1-4b TED 回放 | #103 | The TED fixture and baseline exist; same-audio A/B is needed to separate ASR noise from assembly |
| P1-3 ASR 精度 A/B | #104 | Prior comparisons were inconclusive; a controlled A/B must precede any default change |
| P0-6b 失败可见状态 | #105 | Speech failure is visible; translation failure states still need a user-visible contract |
| P1-4 混读/短句 | #106 | The semantic review left mixed-reading and short-sentence cases; attribution and fixes are next |

## Later

No issue is currently parked in Later. Work is opened as an issue before it appears in this view.

## Deferred (not filed)

B3, B4 and the C## candidates are not queued. They remain in the frozen journal and the [`05-architecture-backlog.md`](05-architecture-backlog.md) snapshot; promote one only by opening an issue.

## History

The pre-migration journal, including the old P0/P1 rows and links, is read-only at [`archive/roadmap-journal-2026-11-29.md`](archive/roadmap-journal-2026-11-29.md).
