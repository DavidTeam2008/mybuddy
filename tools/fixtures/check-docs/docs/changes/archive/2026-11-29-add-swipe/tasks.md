> Status: archived
> Provenance: mybuddy@abc1234

# Delivery Contract

- Change: 2026-11-29-add-swipe
- Issue: #12
- Base: abc1234
- Scope allow: `Duiyi/Features/Navigation`
- Scope deny: `Duiyi/Domain`
- Acceptance: A1=module page returns home after the swipe
- Verify: `tools/test-ui.sh`
- Evidence: `.device-state/swipe-run/`
- Archive gate: task checked + UI evidence + delta merged

## Tasks

### Task 1: Add the edge-swipe policy

- [ ] Task 1: Pushed pages return home on a left-edge swipe.

1. Apply the policy to the root container.
   - Expected: module pages return home.
   - Files: `Duiyi/Features/Navigation/EdgeSwipeBackPolicy.swift`
   - Verify: `tools/test-ui.sh`
   - Covers: R1/S1.1/A1

### Task 2: Cover the threshold

- [ ] Task 2: Tests cover the edge width and drift threshold.

1. Add unit tests for the policy.
   - Expected: below-threshold swipes do not pop.
   - Files: `DuiyiTests/EdgeSwipeBackPolicyTests.swift`
   - Verify: `tools/test-unit.sh`
   - Covers: R1/S1.1/A1

### Task 3: Archive

- [ ] Task 3: Merge the delta and archive the change.

1. Merge the delta and record the manifest.
   - Expected: spec is current and the manifest matches.
   - Files: `docs/specs/navigation.md`
   - Verify: `python3 tools/check-docs.py --rules DOC011`
   - Covers: R1/S1.1/A1
