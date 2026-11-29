# Research index

> Layer index. Policy: [`../evidence/README.md`](../evidence/README.md); rules: [`../AGENTS.md`](../AGENTS.md) §4.
> Every research page is registered here. Registration is required (checker DOC004); every page carries `Status: snapshot` plus `Class`, `Date`, `Provenance`, `Question`, `Confidence` and `Evidence`, and is never current truth.

## Durable research

| Page | Topic | Header |
| --- | --- | --- |
| [`app-icon-launch-screen.md`](app-icon-launch-screen.md) | App icon and launch-screen requirements (Apple, Nov 2026) | Status: snapshot; Class: durable; Evidence: portable |
| [`asr-accuracy-root-cause-2026-11-28.md`](asr-accuracy-root-cause-2026-11-28.md) | ASR accuracy root cause and safe options (P1-3 / P1-1) | Status: snapshot; Class: durable; Evidence: portable; local run IDs |
| [`decision-audit-2026-11-29.md`](decision-audit-2026-11-29.md) | Audit of the [D decisions](../decisions.md) against code and docs | Status: snapshot; Class: durable; Evidence: portable |
| [`face-to-face-dual-locale-quality.md`](face-to-face-dual-locale-quality.md) | Face-to-face dual-locale quality and A/B protocol | Status: snapshot; Class: durable; Evidence: portable; local run IDs |
| [`fixture-injection.md`](fixture-injection.md) | Real-device fixture audio injection: evaluation and prototype | Status: snapshot; Class: durable; Evidence: portable |
| [`simultaneous-translation-quality.md`](simultaneous-translation-quality.md) | Simultaneous-interpretation quality: TED comparison and options | Status: snapshot; Class: durable; Evidence: portable |
| [`speech-transcriber-segmentation.md`](speech-transcriber-segmentation.md) | SpeechTranscriber segmentation and false sentence-boundary research | Status: snapshot; Class: durable; Evidence: portable |

## Snapshot records and audits

| Page | Topic | Header |
| --- | --- | --- |
| [`fixture-semantic-review-2026-11-28.md`](fixture-semantic-review-2026-11-28.md) | Semantic review of the fix-full-edge fixture run | Status: snapshot; Class: snapshot; Evidence: local-only |
| [`history-delete-list-crash.md`](history-delete-list-crash.md) | History delete crash: root cause and fix | Status: snapshot; Class: snapshot; Evidence: portable |
| [`ui-final-audit.md`](ui-final-audit.md) | Liquid Glass final acceptance (#49) | Status: snapshot; Class: snapshot; Evidence: local-only |
| [`ui-glass-chrome.md`](ui-glass-chrome.md) | System chrome and face-to-face glass (#45) | Status: snapshot; Class: snapshot; Evidence: local-only |
| [`ui-glass-detail.md`](ui-glass-detail.md) | Task-detail system chrome (#61) | Status: snapshot; Class: snapshot; Evidence: local-only |
| [`ui-glass-history.md`](ui-glass-history.md) | History system chrome (#60) | Status: snapshot; Class: snapshot; Evidence: local-only |
| [`ui-glass-home.md`](ui-glass-home.md) | Home system chrome (#46) | Status: snapshot; Class: snapshot; Evidence: local-only |
| [`ui-glass-interpretation.md`](ui-glass-interpretation.md) | Interpretation system chrome (#47) | Status: snapshot; Class: snapshot; Evidence: local-only |
| [`ui-glass-meeting.md`](ui-glass-meeting.md) | Meeting system chrome (#48) | Status: snapshot; Class: snapshot; Evidence: local-only |
| [`ui-hit-targets.md`](ui-hit-targets.md) | 44 pt hit targets and accessibility baseline (#44) | Status: snapshot; Class: snapshot; Evidence: local-only |
| [`ui-secondary-final-audit.md`](ui-secondary-final-audit.md) | Liquid Glass secondary-page acceptance (#62) | Status: snapshot; Class: snapshot; Evidence: local-only |
| [`ui-tokens.md`](ui-tokens.md) | Semantic tokens and system light/dark (#43) | Status: snapshot; Class: snapshot; Evidence: local-only |
| [`xcode-27-appearance-audit.md`](xcode-27-appearance-audit.md) | Xcode 27 system appearance audit (#42) | Status: snapshot; Class: snapshot; Evidence: local-only |
| [`startup-performance-case.md`](startup-performance-case.md) | 200 ms startup target: negative result and evidence chain | Status: snapshot; Class: snapshot; Evidence: local-only |

## Case study move

[`startup-performance-case.md`](startup-performance-case.md) is the moved startup case study. The old [`../case-startup-performance.md`](../case-startup-performance.md) path is a one-phase redirect stub so D1 links keep working.

## Rules

- File name: `<topic>-YYYY-MM-DD.md`; one question per page; link the issue or decision it informed.
- Header: `Status`, `Class`, `Date`, `Provenance`, `Evidence`, `Question`, `Confidence`; investigations add the record header.
- No owner/priority/next-step tables. If a page implies work, open or link a GitHub issue.
- Raw evidence stays in `.device-state/`; the committed page keeps commands, run IDs and redacted paths only.
