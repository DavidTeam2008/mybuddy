#!/usr/bin/env python3
"""Deterministic architecture boundary gate for the four non-App rules.

The rules are defined in ``docs/02-architecture.md`` §1:
- Domain imports only Foundation/CoreGraphics-level modules.
- Features do not import Speech/AVFAudio/AVFoundation/SwiftData; Translation
  is allowed only in the shared Host.
- Features do not reference another Feature's ViewModel.
- Services and DesignSystem do not reference Feature ViewModels.
- New staged Swift files stay below the 800-line ratchet.

Dependency-free and read-only. ``tools/check-static.sh`` invokes it.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

SKIP_DIRS = {".git", ".device-state", ".claude", "node_modules", "DerivedData", ".build"}
TRACKED_DIRS = ("Duiyi/Domain", "Duiyi/Features", "Duiyi/Services", "Duiyi/DesignSystem")
DOMAIN_BANNED = {"SwiftUI", "Speech", "AVFAudio", "AVFoundation", "Translation", "SwiftData", "FoundationModels"}
FEATURE_BANNED = {"Speech", "AVFAudio", "AVFoundation", "SwiftData"}
DESIGNSYSTEM_BANNED = {"Speech", "AVFAudio", "AVFoundation", "SwiftData", "FoundationModels"}
TRANSLATION_HOST = "Duiyi/Features/Shared/TranslationHostView.swift"
NEW_FILE_MAX_LINES = 800

IMPORT_RE = re.compile(
    r"^\s*(?:@\w+(?:\([^)]*\))?\s+)*import\s+([A-Za-z_][A-Za-z0-9_]*)",
    re.MULTILINE,
)
VM_RE = re.compile(r"\b(?:final\s+)?(?:class|struct|actor)\s+([A-Za-z_][A-Za-z0-9_]*ViewModel)\b")


def rel(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix()


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def iter_swift(root: Path, directory: str):
    base = root / directory
    if not base.is_dir():
        return
    for path in sorted(base.rglob("*.swift")):
        if path.is_file() and not any(part in SKIP_DIRS for part in path.relative_to(root).parts):
            yield path


def mask_swift(text: str) -> str:
    """Remove comments and string literals while preserving newlines."""
    out: list[str] = []
    index = 0
    length = len(text)
    state = "code"
    while index < length:
        if state == "code":
            if text.startswith("//", index):
                state = "line"
                index += 2
            elif text.startswith("/*", index):
                state = "block"
                index += 2
            elif text.startswith('"""', index):
                state = "multiline"
                index += 3
            elif text[index] == '"':
                state = "string"
                index += 1
            else:
                out.append(text[index])
                index += 1
        elif state == "line":
            if text[index] == "\n":
                out.append("\n")
                state = "code"
            index += 1
        elif state == "block":
            if text.startswith("*/", index):
                state = "code"
                index += 2
            else:
                if text[index] == "\n":
                    out.append("\n")
                index += 1
        elif state == "string":
            if text[index] == "\\":
                index += 2
            elif text[index] == '"':
                state = "code"
                index += 1
            else:
                index += 1
        else:  # multiline
            if text.startswith('"""', index):
                state = "code"
                index += 3
            else:
                index += 1
    return "".join(out)


def feature_of(path: str) -> str | None:
    parts = path.split("/")
    if len(parts) >= 3 and parts[0] == "Duiyi" and parts[1] == "Features":
        return parts[2]
    return None


def collect_view_models(root: Path) -> dict[str, str]:
    owners: dict[str, str] = {}
    for path in iter_swift(root, "Duiyi/Features"):
        rp = rel(root, path)
        feature = feature_of(rp)
        if feature is None:
            continue
        for name in VM_RE.findall(mask_swift(read_text(path))):
            owners.setdefault(name, feature)
    return owners


def check_imports(root: Path, add) -> None:
    for path in iter_swift(root, "Duiyi/Domain"):
        rp = rel(root, path)
        imports = set(IMPORT_RE.findall(mask_swift(read_text(path))))
        for name in sorted(imports & DOMAIN_BANNED):
            add(f"{rp}: Domain must not import {name}")
    for path in iter_swift(root, "Duiyi/Features"):
        rp = rel(root, path)
        imports = set(IMPORT_RE.findall(mask_swift(read_text(path))))
        for name in sorted(imports & FEATURE_BANNED):
            add(f"{rp}: Features must not import {name}")
        if "Translation" in imports and rp != TRANSLATION_HOST:
            add(f"{rp}: Translation is allowed only in {TRANSLATION_HOST}")
    for path in iter_swift(root, "Duiyi/DesignSystem"):
        rp = rel(root, path)
        imports = set(IMPORT_RE.findall(mask_swift(read_text(path))))
        for name in sorted(imports & DESIGNSYSTEM_BANNED):
            add(f"{rp}: DesignSystem must not import {name}")


def check_view_model_refs(root: Path, owners: dict[str, str], add) -> None:
    patterns = {name: re.compile(rf"\b{re.escape(name)}\b") for name in owners}
    for path in iter_swift(root, "Duiyi/Features"):
        rp = rel(root, path)
        own_feature = feature_of(rp)
        code = mask_swift(read_text(path))
        for name, owner in owners.items():
            if owner == own_feature:
                continue
            if patterns[name].search(code):
                add(f"{rp}: references another Feature's ViewModel {name} ({owner})")
    for directory in ("Duiyi/Services", "Duiyi/DesignSystem"):
        for path in iter_swift(root, directory):
            rp = rel(root, path)
            code = mask_swift(read_text(path))
            for name in owners:
                if patterns[name].search(code):
                    add(f"{rp}: {directory.split('/')[1]} references Feature ViewModel {name}")


def check_new_file_ratchet(root: Path, add) -> None:
    result = subprocess.run(
        ["git", "-C", str(root), "diff", "--cached", "--name-only", "--diff-filter=A", "--", "*.swift"],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        return
    for rp in [line.strip() for line in result.stdout.splitlines() if line.strip()]:
        path = root / rp
        if not path.is_file():
            continue
        lines = len(read_text(path).splitlines())
        if lines > NEW_FILE_MAX_LINES:
            add(f"{rp}: new Swift file has {lines} lines; ratchet is {NEW_FILE_MAX_LINES}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Architecture boundary gate")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args(argv)
    root = args.root.expanduser().resolve()
    if not (root / "AGENTS.md").is_file():
        print(f"[FAIL] not a mybuddy root: {root}", file=sys.stderr)
        return 2

    findings: list[str] = []

    def add(message: str) -> None:
        findings.append(message)

    owners = collect_view_models(root)
    check_imports(root, add)
    check_view_model_refs(root, owners, add)
    check_new_file_ratchet(root, add)

    if findings:
        for message in findings:
            print(f"[FAIL] {message}", file=sys.stderr)
        print(f"check-architecture: FAIL ({len(findings)} findings)", file=sys.stderr)
        return 1
    print("check-architecture: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
