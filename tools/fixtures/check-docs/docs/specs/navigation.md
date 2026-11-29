# navigation Specification

> Status: current
> Provenance: mybuddy@abc1234
> Verified: 2026-11-29

## Purpose

Lets a user return from a pushed page with a left-edge swipe, without a visible back control on every screen.

## Requirements

### Requirement: Edge swipe returns to the previous page

Requirement ID: R1

The system SHALL return to the previous page when a user swipes right from the left screen edge past the trigger threshold.

#### Scenario: Module page returns home

Scenario ID: S1.1

- **GIVEN** the user is on a module page pushed from home
- **WHEN** the user swipes right from the left screen edge past the threshold
- **THEN** the app returns to home

## Changelog

| Date | Change | Issue |
| --- | --- | --- |
| 2026-11-29 | Created in fixture | #12 |
