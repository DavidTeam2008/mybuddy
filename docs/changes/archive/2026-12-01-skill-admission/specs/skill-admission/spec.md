# Delta: skill-admission

> Status: archived
> Provenance: mybuddy@3614b71
> Archived: 2026-12-01
> Reason: merged into docs/specs/skill-admission.md
> Superseded by: ../../../specs/skill-admission.md
> Issue: #120
> Base: 3614b71

## Purpose

Project skills are admitted by deterministic, auditable rules instead of a fixed per-path allowlist, so a new skill does not require a checker constant and a staged skill cannot become an unreviewed instruction surface.

## ADDED Requirements

### Requirement: Add-only admission scope

Requirement ID: R1

The system SHALL admit only new project skill files at `.claude/skills/<kebab>/SKILL.md` and SHALL reject every other staged path under `.claude/`, while leaving every tracked `SKILL.md` immutable.

#### Scenario: A valid new skill path is admitted

Scenario ID: S1.1

- **GIVEN** a staged new file at the canonical skill path for `example-skill` that satisfies R2–R3
- **WHEN** the admission check runs
- **THEN** it exits 0 and reports no `H1` finding
- **AND** the file is the only staged path under `.claude/`

#### Scenario: A non-skill path is rejected

Scenario ID: S1.2

- **GIVEN** a staged path under `.claude/` that is not exactly `.claude/skills/<kebab>/SKILL.md`, including a lowercase `skill.md`, a support file, or a command/agent/settings path
- **WHEN** the admission check runs
- **THEN** it exits 1 with `H1 SA1` or `H1 SA2`
- **AND** the path is not skipped as out of scope

#### Scenario: A tracked skill is modified, deleted or renamed

Scenario ID: S1.3

- **GIVEN** a tracked `.claude/skills/<name>/SKILL.md` is staged as `M`, `D` or `R`
- **WHEN** the admission check runs
- **THEN** it exits 1 with `H1 SA2`
- **AND** the tracked file remains unchanged in the committed tree

#### Scenario: A non-regular or empty file is rejected

Scenario ID: S1.4

- **GIVEN** the staged `SKILL.md` is a symlink, a `100755` executable, a gitlink, or an intent-to-add empty blob
- **WHEN** the admission check runs
- **THEN** it exits 1 with `H1 SA3`
- **AND** the checker does not read the link target or the empty blob as skill content

### Requirement: Canonical thin skill document

Requirement ID: R2

The system SHALL require the canonical three-key frontmatter, a body of at most 20 lines and 1500 characters, and exactly one repo-root-relative backticked `docs/agents/<kebab>.md` pointer.

#### Scenario: Canonical frontmatter is accepted

Scenario ID: S2.1

- **GIVEN** a `SKILL.md` starts with `---`, has exactly `name`, a double-quoted single-line `description` of 1–200 characters, and `disable-model-invocation: true`, and closes with `---`
- **WHEN** the admission check runs
- **THEN** it accepts the frontmatter
- **AND** a missing key, unknown key, duplicate key, block scalar, BOM, CR, invalid UTF-8, or a `name` that differs from the directory fails `H1 SA4`

#### Scenario: The body budget is exact

Scenario ID: S2.2

- **GIVEN** a body after the closing `---` with one leading blank line dropped and the file ending with exactly one newline
- **WHEN** the body has 20 lines and 1500 characters, or 21 lines or 1501 characters
- **THEN** the first is accepted and the second fails `H1 SA5`
- **AND** an absolute local path or a non-`\n` line separator fails `H1 SA5`

#### Scenario: Exactly one program-page pointer is required

Scenario ID: S2.3

- **GIVEN** the body contains one distinct backticked `docs/agents/<kebab>.md` pointer
- **WHEN** the admission check runs
- **THEN** the pointer is accepted
- **AND** zero pointers, two distinct pointers, a Markdown link, an external URL, an absolute path or a fragment fails `H1 SA6`

### Requirement: Same-commit program page and registry

Requirement ID: R3

The system SHALL require the program page and the skills-map registry row to be staged with the new skill in the same commit, and SHALL validate both from the index rather than the worktree.

#### Scenario: A complete admission passes

Scenario ID: S3.1

- **GIVEN** the same staged set contains a new `SKILL.md`, a new or modified `docs/agents/<kebab>.md` at index mode `100644` with a non-empty blob, and a new `docs/skills-map.md` row containing the skill name, `(repo skill)` and the same page
- **WHEN** the admission check runs
- **THEN** it exits 0
- **AND** the page and row are part of the candidate commit

#### Scenario: A worktree-only or stale target fails

Scenario ID: S3.2

- **GIVEN** the program page is only in the worktree, is deleted, is empty, is a symlink, or the registry row is already in HEAD, points to another page, or lacks `(repo skill)`
- **WHEN** the admission check runs
- **THEN** it exits 1 with `H1 SA7`
- **AND** the worktree copy does not satisfy the condition

#### Scenario: The docs index registers the page

Scenario ID: S3.3

- **GIVEN** the program page is staged but not registered in `docs/README.md`
- **WHEN** the full pre-commit chain runs
- **THEN** the docs checker reports `DOC004` and the commit is blocked
- **AND** registering the page clears the finding

### Requirement: Standing invariants and diagnostics

Requirement ID: R4

The system SHALL check every tracked project skill against its registry row and program page on every checker run, SHALL grandfather only the four existing skills, and SHALL report admission failures under stable `H1 SA` identifiers.

#### Scenario: Post-admission drift is caught

Scenario ID: S4.1

- **GIVEN** an admitted skill has a tracked `SKILL.md`
- **WHEN** its program page or skills-map row is deleted or renamed
- **THEN** the default checker exits 1 with `H1 SA8`
- **AND** the finding appears without staging the `SKILL.md`

#### Scenario: Legacy skills are grandfathered, not silently admitted

Scenario ID: S4.2

- **GIVEN** the four tracked skills `record-change`, `archive-change`, `verify-tts-text-fidelity` and `verify-utterance-identity`
- **WHEN** the standing check runs
- **THEN** each needs a skills-map row but is exempt from the program-page pointer
- **AND** a `(repo skill)` row without a tracked skill fails `H1 SA8`

#### Scenario: Diagnostics are stable and not softened

Scenario ID: S4.3

- **GIVEN** an admission condition fails
- **WHEN** the checker runs with `--baseline`, `--warn-only` or `--rules H1`
- **THEN** it reports the same `H1 SA<n>` finding and does not soften a blocking failure
- **AND** exit 1 means a policy failure and exit 2 means a git plumbing failure

#### Scenario: A new skill does not edit the legacy list

Scenario ID: S4.4

- **GIVEN** a new project skill satisfies R1–R3
- **WHEN** it is admitted
- **THEN** `LEGACY_SKILLS` is unchanged
- **AND** the admission does not require adding the skill name to a checker constant
