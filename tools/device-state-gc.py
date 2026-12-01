#!/usr/bin/env python3
"""Prune old .device-state run evidence.

Dry-run by default. --apply removes only direct children of known run topics;
source, docs, research and doc-baseline are never touched.
"""

from __future__ import annotations

import argparse
import shutil
import sys
import time
from pathlib import Path

TOPICS = ("fixture-runs", "mic-ab", "harness", "sessions")
PROTECTED = {"doc-baseline"}


def directory_size(path: Path) -> int:
    total = 0
    for item in path.rglob("*"):
        if item.is_file() and not item.is_symlink():
            try:
                total += item.stat().st_size
            except OSError:
                pass
    return total


def format_size(size: int) -> str:
    value = float(size)
    for unit in ("B", "KiB", "MiB", "GiB"):
        if value < 1024 or unit == "GiB":
            return f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} GiB"


def remove(path: Path) -> None:
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.is_dir():
        shutil.rmtree(path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Prune old .device-state run evidence")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--apply", action="store_true", help="delete candidates; default is dry-run")
    parser.add_argument("--keep", type=int, default=10, help="keep the newest N entries per topic")
    parser.add_argument("--older-than", type=int, default=None, help="also prune entries older than DAYS")
    parser.add_argument("--topics", default=",".join(TOPICS))
    args = parser.parse_args(argv)

    if args.keep < 0:
        print("FAIL: --keep must be >= 0", file=sys.stderr)
        return 2
    if args.older_than is not None and args.older_than < 0:
        print("FAIL: --older-than must be >= 0", file=sys.stderr)
        return 2

    root = args.root.expanduser().resolve()
    state = root / ".device-state"
    if not state.is_dir():
        print(f"FAIL: .device-state not found under {root}", file=sys.stderr)
        return 2

    requested = [item.strip() for item in args.topics.split(",") if item.strip()]
    invalid = [item for item in requested if item not in TOPICS or item in PROTECTED]
    if invalid:
        print(f"FAIL: refusing topic(s): {', '.join(invalid)}", file=sys.stderr)
        return 2

    now = time.time()
    candidates: list[tuple[Path, int]] = []
    for topic in requested:
        directory = state / topic
        if not directory.is_dir():
            continue
        entries = sorted(
            (item for item in directory.iterdir() if item.name not in PROTECTED),
            key=lambda item: item.stat().st_mtime,
            reverse=True,
        )
        for index, entry in enumerate(entries):
            age_days = (now - entry.stat().st_mtime) / 86400
            by_count = index >= args.keep
            by_age = args.older_than is not None and age_days >= args.older_than
            if by_count or by_age:
                candidates.append((entry, directory_size(entry)))

    if not candidates:
        print("device-state-gc: nothing to prune")
        return 0

    total = sum(size for _, size in candidates)
    action = "removed" if args.apply else "would remove"
    for path, size in candidates:
        print(f"{action}: {path} ({format_size(size)})")
        if args.apply:
            remove(path)
    print(f"device-state-gc: {action} {len(candidates)} entries, {format_size(total)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
