# Known code-doc conflicts

> Status: current
> Provenance: mybuddy@c3d21c3
> A register, not a second truth. Code and tests are the fact source; the frozen decision or spec states intent; a row here states only that the two disagree.

## Rules

- A row is `code-confirmed` when the named code probe was read at the baseline commit; `runtime unverified` means the user-visible effect was not reproduced on device. `hypothesis` means the product intent itself is unrecorded.
- While a row is open, the doc that carries the claim gets `> Known conflicts: #N` in its header once an issue is filed. The register row and the header must name the same tracker.
- Closing requires a code fix or a decision/spec change, plus the probe no longer showing a conflict. Do not close a row by deleting the register entry.
- Until migration Phase 4, no issue is filed for these rows; the tracker column carries `P4` (planned) and every row has a `Review by` date. Phase 4 opens one issue per row and replaces `P4` with `#N`. This is the only place a planned tracker marker is allowed.

## Register

| ID | Claim (doc home) | Current code | Label | Tracker | Review by |
| --- | --- | --- | --- | --- | --- |
| d6.summary_digest_fallback | `decisions.md` D6 and `01`/`02`/`03`/`04`/`GLOSSARY` say a failed summary shows no digest and never claims Apple Intelligence | `FoundationModelsSummarizer.summarize` returns `Self.digest` when availability is not `.available`, generation throws, or output is empty; `SummarySheet` can label a non-AI result as Apple 智能生成 | code-confirmed / runtime unverified | P4 | 2026-12-15 |
| tts.queue_hard_limit_and_oldest_eviction | `decisions.md` v1 冻结口径 and `01`/`02`/`03` say the queue is hard-capped and drops the shortest confirmations first, then the oldest job | `InterpretationViewModel.dropSurplusShortConfirmations` removes only compact clauses (≤4 chars) and `break`s when none exists; no oldest-job eviction, so a long-clause burst can exceed the cap | code-confirmed | P4 | 2026-12-15 |
| preferences.manual_default_docs_stale | D13 and the code default are manual; `03` still describes automatic routing as the default and `01`/`GLOSSARY` describe automatic routing without the mode qualifier | `PreferencesStore.conversationListeningMode` defaults to `.manual` when the key is absent; `ConversationViewModel` requests only the tapped side in manual mode | code-confirmed | P4 | 2026-12-15 |
| tts.assistive_preference_missing | `decisions.md` v1 冻结口径, `01` and `03` say `prefersAssistiveTechnologySettings` is set to respect assistive technology | `rg prefersAssistiveTechnology Duiyi` finds nothing; `SystemSpeechSynthesizer` never sets the property, and `04` still lists it as a v1 to-do | static code-confirmed | P4 | 2026-12-15 |
| interpretation.auto_start_mismatch | `01` §3.3 says simultaneous/automatic mode starts by switch; `01` §3.6 says a module does not auto-start and waits for “轻点开始” | `InterpretationViewModel` and `MeetingViewModel` both pass `autoStart: false`; settings expose no auto-start control | static code-confirmed | P4 | 2026-12-15 |
| language.capability_gate_partial | v1 冻结口径 says all language-selection entry points share one observable capability snapshot | Only `HomeSettingsSheet` calls `refreshCapabilities` and passes `unavailableLanguages`; the other `LanguageChipGrid` uses default to empty, and `SystemLanguageCatalog` probes once per lifetime | static code-confirmed | P4 | 2026-12-15 |
| history.delete_export_snapshot | Product intent is unrecorded: deleting a task should arguably delete its exported snapshot; `01` describes task deletion and 7-day cleanup separately | `HistoryViewModel.deleteTask` deletes only the SwiftData task; `TranscriptExportService` keeps snapshots by mtime for up to 7 days | hypothesis (product intent unrecorded) | P4 | 2026-12-15 |

## Related registers

- Probe definitions and machine checks: [`../tools/doc-facts.json`](../tools/doc-facts.json) (`conflicts`) and checker rule DOC018.
- Frozen decisions: [`decisions.md`](decisions.md). Current behavior: [`01-product-design.md`](01-product-design.md). Architecture probes: [`02-architecture.md`](02-architecture.md).
- Investigation evidence: [`research/decision-audit-2026-11-29.md`](research/decision-audit-2026-11-29.md).
