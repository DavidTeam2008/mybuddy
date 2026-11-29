---
name: archive-change
description: "Archive a completed docs/changes item, merge its delta into docs/specs, and prepare the issue for closure."
disable-model-invocation: true
---

Read `docs/agents/archive-change.md` and follow it for the issue number or URL in the invocation arguments. If no argument is present, stop and ask for the issue number.

This skill archives the change files and updates the spec/manifest; it does not commit, push, or close the issue. Report the result and ask for the separate commit/close step.
