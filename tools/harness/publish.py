#!/usr/bin/env python3
"""Publish a redacted harness audit report to docs/research/.

The local report stays in ``.device-state/``. Publishing is opt-in, requires a
clean tree, and only writes the research page plus its index row. It never
creates issues or edits product code.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REQUIRED = ("Status:", "Class:", "Date:", "Provenance:", "Question:", "Confidence:", "Evidence:")
FORBIDDEN = ("/Users/", "/home/")


def fail(message: str) -> int:
    print(f"[FAIL] {message}", file=sys.stderr)
    return 2


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Publish a harness audit report")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--date", required=True)
    args = parser.parse_args(argv)

    root = args.root.expanduser().resolve()
    report = args.report.expanduser().resolve()
    if not report.is_file():
        return fail(f"report not found: {report}")
    dirty = subprocess.run(
        ["git", "-C", str(root), "status", "--porcelain"], capture_output=True, text=True
    ).stdout.strip()
    if dirty:
        return fail("publish requires a clean worktree")

    text = report.read_text(encoding="utf-8")
    missing = [field for field in REQUIRED if field not in text]
    if missing:
        return fail(f"report missing header fields: {', '.join(missing)}")
    if any(token in text for token in FORBIDDEN):
        return fail("report contains an absolute local path")

    target = root / "docs/research" / f"harness-evaluation-{args.date}.md"
    if target.exists():
        return fail(f"target already exists: {target.relative_to(root)}")
    target.write_text(text, encoding="utf-8")

    index = root / "docs/research/README.md"
    index_text = index.read_text(encoding="utf-8")
    anchor = "## Snapshot records and audits\n\n| Page | Topic | Header |\n| --- | --- | --- |\n"
    row = (
        f"| [`harness-evaluation-{args.date}.md`](harness-evaluation-{args.date}.md) "
        f"| Harness audit snapshot for {args.date} "
        "| Status: snapshot; Class: snapshot; Evidence: portable |\n"
    )
    if anchor not in index_text:
        target.unlink(missing_ok=True)
        return fail("research index table anchor not found")
    if f"harness-evaluation-{args.date}.md" in index_text:
        target.unlink(missing_ok=True)
        return fail("research index already contains this page")
    index.write_text(index_text.replace(anchor, anchor + row, 1), encoding="utf-8")
    print(f"[OK] published {target.relative_to(root)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
