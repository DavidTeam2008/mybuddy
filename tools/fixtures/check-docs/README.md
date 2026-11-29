# Fixture product

A mini product used only by the documentation checker tests.

## Build and test

```
python3 tools/check-docs.py --root fixture
```

Expected: `[OK]` and exit 0. A mutation of this tree must fail; the mutation suite is the sibling file test-check-docs.py in the prototype tools directory.
