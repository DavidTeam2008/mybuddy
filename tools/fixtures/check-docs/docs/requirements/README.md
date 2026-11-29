# Requirements layer (compatibility index)

> Legacy checker test vector only. The real repository does not create `docs/requirements/`; its homes are `docs/specs/` and `docs/changes/`.
> Not a home: specs live in [`../specs/`](../specs/), changes in [`../changes/`](../changes/).

| Concept | Canonical location |
| --- | --- |
| Current spec | `docs/specs/<capability>.md` |
| Proposal / design / tasks | `docs/changes/<id>/` |
| Delta | `docs/changes/<id>/specs/<capability>/spec.md` |
| Archive | `docs/changes/archive/` |
| Validation | `python3 tools/check-docs.py --rules DOC009,DOC010,DOC011` |

No OpenSpec CLI. Templates: [`spec-template.md`](spec-template.md), [`change-template.md`](change-template.md).
