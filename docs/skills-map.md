# Skills → document home

> Skill pointers only. **Mattpocock and existing verification skills are untouched; new project skills follow [`agents/skill-admission.md`](agents/skill-admission.md); the four existing repo skills are grandfathered.**
> The router carries short pointers; this page is the full map. Skills read and write the homes below; they never create a parallel document.

| Skill | Reads | Writes / points to | Constraint |
| --- | --- | --- | --- |
| `research` | issue question, primary sources | `docs/research/<topic>-YYYY-MM-DD.md` + [`research/README.md`](research/README.md) | evidence only, never current truth; no owner/status table |
| `domain-modeling` | `GLOSSARY.md`, `decisions.md` | `GLOSSARY.md` terms, `decisions.md` D# rows | do not create an ADR directory; do not copy a decision into a second table |
| `code-review` | `docs/specs/` contract, `AGENTS.md` standards | review output in the PR | no new standards doc |
| `tdd` | spec Scenarios, change `Covers` | tests; `Covers: R#/S#/A#` in `tasks.md` | no separate test plan |
| `diagnosing-bugs` | `docs/agents/device-testing.md`, code | investigation record in `docs/research/` | symptom/evidence/root cause/exclusions/fix/rollback; no queue state |
| `prototype` | design question | throwaway code under `.device-state/`; write-up in `docs/research/` | a prototype never becomes truth |
| `to-spec` | GitHub issue + `docs/01`/`docs/02` | `docs/changes/<id>/proposal.md` + delta spec | issue is a proposal, never a spec home |
| `record-change` (repo skill) | [`agents/record-change.md`](agents/record-change.md) + GitHub issue + `docs/changes/templates/` | `docs/changes/<id>/` + delta spec | issue is planning; `docs/specs` is the contract; never copy the issue body |
| `archive-change` (repo skill) | [`agents/archive-change.md`](agents/archive-change.md) + completed `docs/changes/<id>/` + issue evidence | `docs/changes/archive/<id>/` + manifest + merged spec | archive only after tasks/evidence; does not commit or close |
| `implement-spec` | `docs/changes/<id>/tasks.md` | code + checked tasks + evidence | one checkbox per task; no second status source |
| `to-tickets` | `docs/04` view, specs | GitHub issues | GitHub issues are the queue |
| `triage` | open issues, [`agents/triage-labels.md`](agents/triage-labels.md) | labels on issues | label strings are the five canonical roles |
| `wayfinder` | map issue + [`agents/issue-tracker.md`](agents/issue-tracker.md) | sub-issues, blockers, claims | issues remain the queue; no local map file |
| `pr` | issue, spec/change, evidence | PR body links | do not copy acceptance criteria into the PR |
| `writing-for-agents` | `AGENTS.md`, `docs/AGENTS.md` | router/directory rules | keep 78/150 budgets; do not edit mattpocock/existing skills; new project skills follow [`agents/skill-admission.md`](agents/skill-admission.md) |
| `codebase-design` | `docs/02-architecture.md` | deep-module vocabulary in design docs | no new document home |
| `verify-utterance-identity` (repo skill) | `.claude/skills/verify-utterance-identity/SKILL.md` | run `tools/verify-utterance-identity.sh`; evidence in `.device-state/` | SKILL.md untouched; evidence path only |
| `verify-tts-text-fidelity` (repo skill) | `.claude/skills/verify-tts-text-fidelity/SKILL.md` | run `tools/verify-tts-text-fidelity.sh`; evidence in `.device-state/` | SKILL.md untouched; known baseline in [`verification.md`](verification.md) |
| `harness-audit` (repo skill) | [`agents/harness-audit.md`](agents/harness-audit.md) | `.device-state/harness/<date>-<sha>/`; optional research page with `--publish` | read-only; publish only on request; admitted per the skill rule page |

## Enforcement

- The pre-commit hook runs `check-docs.py --guard-skills` after `check-static.sh`; H1 admits new skills through SA1–SA8 and keeps tracked `SKILL.md` files immutable. Rule page: [`agents/skill-admission.md`](agents/skill-admission.md).
- The router lists one line per skill group; this page is the only detailed map.
- A skill that needs a fact links the owning doc; it never restates it. New repo-skill rows follow the canonical shape in the rule page.
