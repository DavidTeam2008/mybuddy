# Design: swipe-back

> Status: archived
> Provenance: mybuddy@abc1234

## Decisions

1. Option A: a custom edge-gesture policy — chosen for consistent thresholds across pages.
2. Option B: rely on the system navigation bar — rejected because the product hides it on module pages.

## Risks

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Gesture fights a horizontal control | swipe does not navigate | edge width and vertical-drift threshold |

## Verification

- `tools/test-ui.sh` → the navigation scenario passes.

## Rollback

Remove the policy from the root container; system pop behavior returns.
