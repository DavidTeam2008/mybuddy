#!/usr/bin/env python3
"""Mutation suite for tools/check-docs.py.

Runs the checker against the clean fixture (must exit 0), then applies one
mutation at a time to a temporary copy and asserts the expected rule fires.
A blocking mutation must exit 1; an advisory-only mutation must exit 0 while
still reporting the rule. Also proves the exact-tuple baseline ratchet.

Usage: python3 tools/test-check-docs.py
Exit:  0 all cases pass; 1 any case fails.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHECKER = ROOT / "tools" / "check-docs.py"
FIXTURE = ROOT / "tools" / "fixtures" / "check-docs"


def run_checker(root: Path, *extra: str) -> tuple[int, str]:
    command = [sys.executable, "-I", str(CHECKER), "--root", str(root), *extra]
    result = subprocess.run(command, capture_output=True, text=True)
    return result.returncode, result.stdout + result.stderr


def edit(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise AssertionError(f"anchor not found in {path.name}: {old!r}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def append(path: Path, text: str) -> None:
    with path.open("a", encoding="utf-8") as handle:
        handle.write(text)


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


CASES: list[tuple[str, str, object, int]] = []


def case(name: str, rule: str, exit_code: int = 1):
    def register(fn):
        CASES.append((name, rule, fn, exit_code))
        return fn
    return register


# --- blocking mutations -----------------------------------------------------

@case("DOC001 broken link", "DOC001")
def _(root: Path) -> None:
    edit(root / "docs/README.md", "(01-product-design.md)", "(missing-page.md)")


@case("DOC003 unpaired fence", "DOC003")
def _(root: Path) -> None:
    append(root / "docs/02-architecture.md", "\n```text\nunclosed\n")


@case("DOC004 unregistered page", "DOC004")
def _(root: Path) -> None:
    write(root / "docs/orphan-page.md", "# Orphan\n\n> Status: current\n> Provenance: mybuddy@abc1234\n\nNo index entry.\n")


@case("DOC005 placeholder in live doc", "DOC005")
def _(root: Path) -> None:
    append(root / "docs/01-product-design.md", "\nTODO: finish this section.\n")


@case("DOC006 undefined decision", "DOC006")
def _(root: Path) -> None:
    append(root / "docs/02-architecture.md", "\nSee D99 for the rule.\n")


@case("DOC007 missing status header", "DOC007")
def _(root: Path) -> None:
    edit(root / "docs/02-architecture.md", "> Status: current\n", "")


@case("DOC008 unresolvable SHA", "DOC008")
def _(root: Path) -> None:
    append(root / "docs/02-architecture.md", "\nBaseline commit deadbee.\n")


@case("DOC008 unmarked pre-extraction date", "DOC008")
def _(root: Path) -> None:
    append(root / "docs/02-architecture.md", "\nObserved on 2026-09-24.\n")


@case("DOC008 absolute path", "DOC008")
def _(root: Path) -> None:
    append(root / "docs/02-architecture.md", "\nSee /Users/tester/private/notes.md.\n")


@case("DOC009 missing SHALL", "DOC009")
def _(root: Path) -> None:
    edit(root / "docs/specs/navigation.md", "The system SHALL return", "The system may return")


@case("DOC010 incomplete change", "DOC010")
def _(root: Path) -> None:
    change = root / "docs/changes/2026-11-30-bad"
    write(change / "proposal.md", "> Status: draft\n> Provenance: mybuddy@abc1234\n\n# Proposal\n\n## Why\n\nBecause.\n")
    write(change / "design.md", "> Status: draft\n> Provenance: mybuddy@abc1234\n\n# Design\n\n## Decisions\n\n1. Option A.\n")
    write(change / "tasks.md", "> Status: draft\n> Provenance: mybuddy@abc1234\n\n# Delivery Contract\n\n- Change: bad\n")


@case("DOC011 tampered archive", "DOC011")
def _(root: Path) -> None:
    append(root / "docs/changes/archive/2026-11-29-add-swipe/proposal.md", "\nStray edit.\n")


@case("DOC012 home no longer states fact", "DOC012")
def _(root: Path) -> None:
    edit(root / "docs/01-product-design.md", "20,000 characters", "20,001 characters")


@case("DOC013 code constant drift", "DOC013")
def _(root: Path) -> None:
    edit(root / "Duiyi/Domain/TaskSession.swift", "20_000", "20_001")


@case("DOC014 fact restated outside home", "DOC014")
def _(root: Path) -> None:
    append(root / "docs/02-architecture.md", "\nThe limit is 20,000 characters.\n")


@case("DOC015 unreferenced asset", "DOC015")
def _(root: Path) -> None:
    write(root / "docs/diagrams/extra.svg", "<svg xmlns=\"http://www.w3.org/2000/svg\"></svg>\n")


@case("DOC017 budget exceeded", "DOC017")
def _(root: Path) -> None:
    append(root / "AGENTS.md", "\n" + "\n".join(f"filler {i}" for i in range(10)) + "\n")
    # AGENTS is 60-ish lines; append enough to exceed 80.
    append(root / "AGENTS.md", "\n".join(f"more {i}" for i in range(30)) + "\n")


@case("DOC018 conflict home tracker mismatch", "DOC018")
def _(root: Path) -> None:
    edit(root / "docs/01-product-design.md", "> Known conflicts: #12", "> Known conflicts: #99")


@case("DOC019 local queue table", "DOC019")
def _(root: Path) -> None:
    append(root / "docs/work-queue.md", "\n| ID | State | Item |\n| --- | --- | --- |\n| W-001 | now | Ship it |\n")


@case("DOC019 roadmap row without issue", "DOC019")
def _(root: Path) -> None:
    edit(root / "docs/04-roadmap.md", "| Resolve the digest fallback | #12 |", "| Resolve the digest fallback | later |")


@case("DOC020 hardcoded D range", "DOC020")
def _(root: Path) -> None:
    append(root / "docs/02-architecture.md", "\nAll of D1–D14 apply.\n")


@case("DOC021 stale canvas token", "DOC021")
def _(root: Path) -> None:
    append(root / "docs/01-product-design.md", "\nCanvas is #12141A.\n")


@case("DOC022 sole-source claim outside allowed doc", "DOC022")
def _(root: Path) -> None:
    append(root / "docs/01-product-design.md", "\nThis file is the 唯一真源.\n")


# --- advisory-only mutations ------------------------------------------------

@case("DOC002 missing backticked path (advisory)", "DOC002", exit_code=0)
def _(root: Path) -> None:
    append(root / "docs/02-architecture.md", "\nSee `docs/no-such-file.md`.\n")


@case("DOC016 fake CLI flag (advisory)", "DOC016", exit_code=0)
def _(root: Path) -> None:
    append(root / "docs/02-architecture.md", "\nUse `-duiyi.fakeFlag`.\n")


def main() -> int:
    failures: list[str] = []

    def record(ok: bool, label: str, detail: str = "") -> None:
        print(f"[{'OK' if ok else 'FAIL'}] {label}{(': ' + detail) if detail and not ok else ''}")
        if not ok:
            failures.append(label)

    code, output = run_checker(FIXTURE)
    record(code == 0 and "[OK]" in output, "clean fixture passes strict", output.strip().splitlines()[-1] if output else "")

    for name, rule, mutate, expected_exit in CASES:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "repo"
            shutil.copytree(FIXTURE, target)
            try:
                mutate(target)
            except AssertionError as exc:
                record(False, name, str(exc))
                continue
            code, output = run_checker(target)
            fired = rule in output
            record(code == expected_exit and fired, name, f"exit={code} rule_fired={fired}")

    # H1: the staged-SKILL guard.
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "repo"
        target.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=target, check=True)
        skill = target / ".claude/skills/example/SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_text("# immutable skill\n", encoding="utf-8")
        code, output = run_checker(target, "--guard-skills")
        record(code == 0 and "H1" in output and "[OK]" in output, "H1 clean index passes", f"exit={code}")
        subprocess.run(["git", "add", ".claude/skills/example/SKILL.md"], cwd=target, check=True)
        code, output = run_checker(target, "--guard-skills")
        record(code == 1 and "H1" in output and "FAIL" in output, "H1 staged SKILL.md rejected", f"exit={code}")

        subprocess.run(["git", "reset", "-q"], cwd=target, check=True)
        allowed = target / ".claude/skills/record-change/SKILL.md"
        allowed.parent.mkdir(parents=True)
        allowed.write_text("# project adapter\n", encoding="utf-8")
        subprocess.run(["git", "add", ".claude/skills/record-change/SKILL.md"], cwd=target, check=True)
        code, output = run_checker(target, "--guard-skills")
        record(code == 0 and "H1" in output and "[OK]" in output, "H1 allowlisted project skill accepted", f"exit={code}")

    # Baseline ratchet: a known finding is suppressed, a new one still fails.
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "repo"
        shutil.copytree(FIXTURE, target)
        baseline = Path(tmp) / "baseline.json"
        code, output = run_checker(target, "--write-baseline", str(baseline))
        record(code == 0 and baseline.is_file(), "baseline written from clean fixture")
        edit(target / "Duiyi/Domain/TaskSession.swift", "20_000", "20_001")
        code, output = run_checker(target, "--baseline", str(baseline))
        record(code == 1 and "DOC013" in output, "new violation beats baseline", f"exit={code}")
        code, output = run_checker(target, "--baseline", str(baseline), "--warn-only")
        record(code == 0 and "DOC013" in output, "warn-only keeps baseline run green", f"exit={code}")

    # Baseline counts occurrences, not unique keys: a second identical finding
    # in the same file must still fail after one occurrence is baselined.
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "repo"
        shutil.copytree(FIXTURE, target)
        baseline = Path(tmp) / "baseline.json"
        append(target / "docs/01-product-design.md", "\nTODO: duplicate baseline probe\n")
        code, _ = run_checker(target, "--write-baseline", str(baseline))
        record(code == 0 and baseline.is_file(), "duplicate baseline written from one occurrence")
        append(target / "docs/01-product-design.md", "\nTODO: duplicate baseline probe\n")
        code, output = run_checker(target, "--baseline", str(baseline))
        record(code == 1 and "DOC005" in output, "duplicate baseline occurrence is new", f"exit={code}")

    total = len(CASES) + 9
    print(f"[{'OK' if not failures else 'FAIL'}] {total - len(failures)}/{total} mutation cases passed")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
