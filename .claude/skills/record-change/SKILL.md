---
name: record-change
description: "Record a /to-spec GitHub issue as a project change under docs/changes/<id>/."
disable-model-invocation: true
---

Read `docs/agents/record-change.md` and follow it for the issue number or URL in the invocation arguments. If no argument is present, stop and ask for the issue number.

This is an explicit project adapter, not a fork of `to-spec`: the GitHub issue is the planning reference; `docs/changes/<id>/` is the change plan; `docs/specs/<capability>.md` is the capability contract. Do not archive, close the issue, or edit product code in this step.
