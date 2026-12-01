# Verification matrix and test counts

> Status: current
> Provenance: mybuddy@c3d21c3
> This page is the sole home of test counts, the verification matrix and the device baseline. Other docs link here; they never repeat a count.

## Counts at `c3d21c3` (2026-11-29)

| Metric | Value | How measured |
| --- | --- | --- |
| Unit tests | 575 个单测（`@Test` 声明；参数化展开 610 个用例） | `rg -c '^\s*@Test\b' DuiyiTests -g '*.swift'` summed per file; runner prints logical/expanded |
| UI tests | 13 个 UI | `rg -c 'func test' DuiyiUITests` summed per file |
| Tooling tests | Python stdlib tests under `tools/tests/` (6 files: fixture score, mic A/B, lint gate, harness audit, architecture, device-state GC) | `tools/test-tools.sh` |
| Third-party dependencies | 0 | product runtime: no package manager manifest, system frameworks only; lint tools are dev-only |

The archived journal and research snapshots record 575 logical / 610 expanded unit cases at this baseline; those are the current declaration and case counts, not stale. `DOC013` compares this page's `tests.unit`/`tests.ui` probes in [`../tools/doc-facts.json`](../tools/doc-facts.json) and fails on drift. All code constants and conflict probes are cross-checked in [`invariants.tsv`](invariants.tsv).

## Matrix

| Surface | Command / entry | Expected result |
| --- | --- | --- |
| Build | `xcodebuild -project Duiyi.xcodeproj -scheme Duiyi -destination 'platform=iOS Simulator,name=iPhone 17 Pro Max' build` | exit 0 |
| Unit tests | `tools/test-unit.sh` | 575 logical / 610 expanded pass; no skip allowed |
| UI tests | `tools/test-ui.sh` | 12 pass + 1 known simulator speech skip (skip only on simulator; a device without `SpeechTranscriber` fails); any other skip fails |
| Tools | `tools/test-tools.sh` | all Python tooling tests pass |
| Static | `tools/check-static.sh` | exit 0 on a clean tree; includes architecture boundaries and the new-file ratchet |
| CI | `.github/workflows/ci.yml` | docs, static, tooling and Semgrep on PR/main; macOS unit/UI and coverage are not yet in CI |
| Lint | `tools/lint.sh --all` | exit 0 at baseline; SwiftLint warnings are errors; `--staged` is the pre-commit gate |
| Harness audit | `tools/harness/audit.sh --all` | exit 0; writes only `.device-state/harness/<date>-<sha>/` unless `--publish` |
| Utterance identity | `tools/verify-utterance-identity.sh` | bounded exhaustive replay passes (exit 0 at baseline) |
| TTS text fidelity | `tools/verify-tts-text-fidelity.sh` | known baseline at HEAD: exit 1 with 29 failures; the fingerprint and scope are recorded in `.claude/skills/verify-tts-text-fidelity/SKILL.md`; not a new regression |
| Docs | `python3 tools/check-docs.py` | exit 0; pre-commit runs the strict checker |

## DEBUG flags

These flags are operator contracts for fixture/mic A/B runs; they have no product behavior in Release.

| Flag | Home |
| --- | --- |
| `-duiyi.fixtureModule` | `tools/fixture-run.sh`, `Duiyi/App/DebugAudioFixture.swift` |
| `-duiyi.fixtureUserLanguage` | `tools/fixture-run.sh`, `Duiyi/App/DebugAudioFixture.swift` |
| `-duiyi.fixturePeerLanguage` | `tools/fixture-run.sh`, `Duiyi/App/DebugAudioFixture.swift` |
| `-duiyi.micABSettleSeconds` | `Duiyi/App/DebugMicABRun.swift` (the script uses the default 4 s) |
| `-duiyi.asrContextTerms` | `Duiyi/Services/Speech/BilingualSpeechEngine.swift` |
| `-duiyi.storeFile` | `Duiyi/App/DebugIsolatedStore.swift` (UI-test store isolation) |
| `-duiyi.prefsSuite` | `Duiyi/App/PreferencesStore.swift` (UI-test defaults isolation) |

Every UI test also passes `-duiyi.onboardingComplete YES` and launches through `DuiyiUITests/UITestApp.swift`, so a device run never seeds or deletes the developer's real history or language settings.

## Device baseline

- Reference device: iPhone 13, Release, physical device; iPhone portrait only. High-end reference: a current Pro with Apple Intelligence.
- Simulator is valid for unit/UI/static evidence; it is not proof for startup, microphone, audio route, TTS or thermal behavior. Startup decisions use the D1 protocol (iPhone 13 / Release / warmup 3 / n≥20 / 5 s interval).
- Device procedure, signing, UI automation, acoustic smoke and the DEBUG fixture replay: [`agents/device-testing.md`](agents/device-testing.md).
- Raw run bundles stay in `.device-state/`; only redacted conclusions and run IDs belong in docs.

## Rules

- A behavior change adds or updates its verification row here in the same PR; a code-only change that alters behavior is not done.
- A/B results live in `docs/research/`; this page links the result, not the raw log. One ASR sample is not causal.
