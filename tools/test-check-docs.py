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
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHECKER = ROOT / "tools" / "check-docs.py"
FIXTURE = ROOT / "tools" / "fixtures" / "check-docs"


def clean_git_env() -> dict[str, str]:
    env = dict(os.environ)
    for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        env.pop(key, None)
    env["GIT_CONFIG_GLOBAL"] = "/dev/null"
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    return env


def run_checker(root: Path, *extra: str) -> tuple[int, str]:
    command = [sys.executable, "-I", str(CHECKER), "--root", str(root), *extra]
    result = subprocess.run(command, capture_output=True, text=True, env=clean_git_env())
    return result.returncode, result.stdout + result.stderr


def run_hook(target: Path, name: str) -> tuple[int, str]:
    result = subprocess.run(
        ["bash", str(target / ".githooks" / name)],
        cwd=target, capture_output=True, text=True, env=clean_git_env(),
    )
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


def git_run(target: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [
            "git", "-C", str(target),
            "-c", "user.name=t", "-c", "user.email=t@example.invalid",
            "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null",
            "-c", "core.autocrlf=false", "-c", "diff.renames=false",
            *args,
        ],
        capture_output=True, text=True, env=clean_git_env(),
    )


def git_run_hooks(target: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [
            "git", "-C", str(target),
            "-c", "user.name=t", "-c", "user.email=t@example.invalid",
            "-c", "commit.gpgsign=false",
            "-c", "core.autocrlf=false", "-c", "diff.renames=false",
            *args,
        ],
        capture_output=True, text=True, env=clean_git_env(),
    )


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


@case("DOC017 spec budget exceeded", "DOC017")
def _(root: Path) -> None:
    append(root / "docs/specs/navigation.md", "\n" + "\n".join(f"spec filler {i}" for i in range(210)) + "\n")


@case("DOC017 module AGENTS budget exceeded", "DOC017")
def _(root: Path) -> None:
    write(root / "tools/AGENTS.md", "# tools\n" + "\n".join(f"module filler {i}" for i in range(60)) + "\n")


@case("DOC023 missing research date", "DOC023")
def _(root: Path) -> None:
    write(
        root / "docs/research/missing-2026-12-02.md",
        "# Missing date\n\n> Status: snapshot\n> Class: snapshot\n> Provenance: mybuddy@abc1234\n"
        "> Question: q\n> Confidence: confirmed\n> Evidence: portable\n",
    )


@case("DOC024 broken anchor", "DOC024")
def _(root: Path) -> None:
    append(root / "docs/README.md", "\n[bad anchor](02-architecture.md#no-such-heading)\n")


@case("DOC018 conflict review expired", "DOC018")
def _(root: Path) -> None:
    facts = root / "tools/doc-facts.json"
    text = facts.read_text(encoding="utf-8")
    facts.write_text(text.replace('"review_by": "2026-12-15"', '"review_by": "2000-01-01"'), encoding="utf-8")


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
    checks = 0

    def record(ok: bool, label: str, detail: str = "") -> None:
        nonlocal checks
        checks += 1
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

    # H1: project-skill admission.
    skill_text = (
        "---\n"
        "name: example-skill\n"
        'description: "Example skill for admission tests."\n'
        "disable-model-invocation: true\n"
        "---\n"
        "\n"
        "Read `docs/agents/example.md` and follow it.\n"
    )
    row_text = "| `example-skill` (repo skill) | `docs/agents/example.md` | nothing | thin pointer |\n"

    def admission_repo(tmp: Path) -> Path:
        target = tmp / "repo"
        target.mkdir()
        git_run(target, "init", "-q")
        (target / "README.md").write_text("base\n", encoding="utf-8")
        git_run(target, "add", "README.md")
        git_run(target, "commit", "-q", "-m", "base")
        return target

    def write_admission(
        target: Path,
        *,
        skill: str = skill_text,
        row: str | None = row_text,
        page: bool = True,
    ) -> None:
        skill_path = target / ".claude/skills/example-skill/SKILL.md"
        skill_path.parent.mkdir(parents=True, exist_ok=True)
        skill_path.write_text(skill, encoding="utf-8")
        paths = [".claude/skills/example-skill/SKILL.md"]
        if page:
            page_path = target / "docs/agents/example.md"
            page_path.parent.mkdir(parents=True, exist_ok=True)
            page_path.write_text("# Example program\n\nDo the thing.\n", encoding="utf-8")
            paths.append("docs/agents/example.md")
        if row is not None:
            map_path = target / "docs/skills-map.md"
            map_path.parent.mkdir(parents=True, exist_ok=True)
            map_path.write_text(
                "| Skill | Reads | Writes / points to | Constraint |\n"
                "| --- | --- | --- | --- |\n" + row,
                encoding="utf-8",
            )
            paths.append("docs/skills-map.md")
        git_run(target, "add", *paths)

    def admission_check(target: Path) -> tuple[int, str]:
        return run_checker(target, "--guard-skills")

    with tempfile.TemporaryDirectory() as tmp:
        target = admission_repo(Path(tmp))
        code, output = admission_check(target)
        record(code == 0 and "[OK]" in output and "H1" in output, "H1 clean index passes", f"exit={code}")
        write_admission(target)
        code, output = admission_check(target)
        record(code == 0 and "skill admission clean" in output, "H1 valid new skill admitted", f"exit={code}")

    with tempfile.TemporaryDirectory() as tmp:
        target = admission_repo(Path(tmp))
        write_admission(target)
        git_run(target, "commit", "-q", "-m", "admit")
        skill_path = target / ".claude/skills/example-skill/SKILL.md"
        skill_path.write_text(skill_text.replace("follow it.", "follow it now."), encoding="utf-8")
        git_run(target, "add", ".claude/skills/example-skill/SKILL.md")
        code, output = admission_check(target)
        record(code == 1 and "SA2" in output, "H1 tracked skill modification rejected", f"exit={code}")

    with tempfile.TemporaryDirectory() as tmp:
        target = admission_repo(Path(tmp))
        skill_path = target / ".claude/skills/example-skill/skill.md"
        skill_path.parent.mkdir(parents=True, exist_ok=True)
        skill_path.write_text(skill_text, encoding="utf-8")
        git_run(target, "add", ".claude/skills/example-skill/skill.md")
        code, output = admission_check(target)
        record(code == 1 and "SA2" in output, "H1 lowercase skill.md rejected", f"exit={code}")

    with tempfile.TemporaryDirectory() as tmp:
        target = admission_repo(Path(tmp))
        write_admission(target, page=False)
        code, output = admission_check(target)
        record(code == 1 and "SA7" in output, "H1 missing program page rejected", f"exit={code}")

    with tempfile.TemporaryDirectory() as tmp:
        target = admission_repo(Path(tmp))
        write_admission(target, row=None)
        code, output = admission_check(target)
        record(code == 1 and "SA7" in output, "H1 missing registry row rejected", f"exit={code}")

    with tempfile.TemporaryDirectory() as tmp:
        target = admission_repo(Path(tmp))
        write_admission(target, skill="# no frontmatter\n")
        code, output = admission_check(target)
        record(code == 1 and "SA4" in output, "H1 non-canonical frontmatter rejected", f"exit={code}")

    with tempfile.TemporaryDirectory() as tmp:
        target = admission_repo(Path(tmp))
        long_body = "\n".join(f"line {index}" for index in range(21))
        write_admission(
            target,
            skill=skill_text.replace("Read `docs/agents/example.md` and follow it.", long_body),
        )
        code, output = admission_check(target)
        record(code == 1 and "SA5" in output, "H1 over-budget body rejected", f"exit={code}")

    with tempfile.TemporaryDirectory() as tmp:
        target = admission_repo(Path(tmp))
        two = skill_text.replace(
            "Read `docs/agents/example.md` and follow it.",
            "Read `docs/agents/example.md` and `docs/agents/other.md`.",
        )
        write_admission(target, skill=two)
        code, output = admission_check(target)
        record(code == 1 and "SA6" in output, "H1 multiple pointers rejected", f"exit={code}")

    with tempfile.TemporaryDirectory() as tmp:
        target = admission_repo(Path(tmp))
        write_admission(target)
        skill_path = target / ".claude/skills/example-skill/SKILL.md"
        real = target / "real-skill.md"
        real.write_text(skill_text, encoding="utf-8")
        skill_path.unlink()
        skill_path.symlink_to(real)
        git_run(target, "add", ".claude/skills/example-skill/SKILL.md")
        code, output = admission_check(target)
        record(code == 1 and "SA3" in output, "H1 symlink skill rejected", f"exit={code}")

    with tempfile.TemporaryDirectory() as tmp:
        target = admission_repo(Path(tmp))
        write_admission(target)
        git_run(target, "commit", "-q", "-m", "admit")
        (target / "docs/agents/example.md").unlink()
        git_run(target, "add", "docs/agents/example.md")
        code, output = admission_check(target)
        record(code == 1 and "SA8" in output, "H1 deleted program page caught", f"exit={code}")

    with tempfile.TemporaryDirectory() as tmp:
        target = admission_repo(Path(tmp))
        skill_path = target / ".claude/skills/example-skill/SKILL.md"
        skill_path.parent.mkdir(parents=True, exist_ok=True)
        skill_path.write_text(skill_text, encoding="utf-8")
        git_run(target, "add", "-N", ".claude/skills/example-skill/SKILL.md")
        code, output = admission_check(target)
        record(code == 1 and "SA3" in output, "H1 intent-to-add empty skill rejected", f"exit={code}")

    with tempfile.TemporaryDirectory() as tmp:
        target = admission_repo(Path(tmp))
        write_admission(target)
        skill_path = target / ".claude/skills/example-skill/SKILL.md"
        skill_path.chmod(0o755)
        git_run(target, "add", ".claude/skills/example-skill/SKILL.md")
        code, output = admission_check(target)
        record(code == 1 and "SA3" in output, "H1 executable skill rejected", f"exit={code}")

    with tempfile.TemporaryDirectory() as tmp:
        target = admission_repo(Path(tmp))
        oid = git_run(target, "rev-parse", "HEAD").stdout.strip()
        git_run(
            target, "update-index", "--add", "--cacheinfo",
            f"160000,{oid},.claude/skills/example-skill/SKILL.md",
        )
        code, output = admission_check(target)
        record(code == 1 and "SA3" in output, "H1 gitlink skill rejected", f"exit={code}")

    with tempfile.TemporaryDirectory() as tmp:
        target = admission_repo(Path(tmp))
        linked = skill_text.replace(
            "Read `docs/agents/example.md` and follow it.",
            "Read `docs/agents/example.md`. See [details](foo.md).",
        )
        write_admission(target, skill=linked)
        code, output = admission_check(target)
        record(code == 1 and "SA6" in output, "H1 Markdown link rejected", f"exit={code}")

    with tempfile.TemporaryDirectory() as tmp:
        target = admission_repo(Path(tmp))
        fragment = skill_text.replace(
            "Read `docs/agents/example.md` and follow it.",
            "Read `docs/agents/example.md`. See [jump](#details).",
        )
        write_admission(target, skill=fragment)
        code, output = admission_check(target)
        record(code == 1 and "SA6" in output, "H1 fragment rejected", f"exit={code}")

    with tempfile.TemporaryDirectory() as tmp:
        target = admission_repo(Path(tmp))
        dotdot = skill_text.replace(
            "Read `docs/agents/example.md` and follow it.",
            "Read `docs/agents/example.md`. Do not use `..`.",
        )
        write_admission(target, skill=dotdot)
        code, output = admission_check(target)
        record(code == 1 and "SA6" in output, "H1 backticked dotdot rejected", f"exit={code}")

    with tempfile.TemporaryDirectory() as tmp:
        target = admission_repo(Path(tmp))
        git_run(target, "checkout", "--orphan", "ghost")
        skill_path = target / ".claude/skills/evil/SKILL.md"
        skill_path.parent.mkdir(parents=True, exist_ok=True)
        skill_path.write_text("# no frontmatter\n", encoding="utf-8")
        git_run(target, "add", ".claude/skills/evil/SKILL.md")
        code, output = admission_check(target)
        record(code == 1 and ("SA2" in output or "SA4" in output), "H1 orphan HEAD admission rejected", f"exit={code}")

    with tempfile.TemporaryDirectory() as tmp:
        target = admission_repo(Path(tmp))
        map_path = target / "docs/skills-map.md"
        map_path.parent.mkdir(parents=True, exist_ok=True)
        map_path.write_text(
            "| Skill | Reads | Writes / points to | Constraint |\n"
            "| --- | --- | --- | --- |\n" + row_text,
            encoding="utf-8",
        )
        page_path = target / "docs/agents/example.md"
        page_path.parent.mkdir(parents=True, exist_ok=True)
        page_path.write_text("# Example program\n\nOld.\n", encoding="utf-8")
        git_run(target, "add", "docs/skills-map.md", "docs/agents/example.md")
        git_run(target, "commit", "-q", "-m", "row")
        write_admission(target)
        (target / "docs/agents/example.md").write_text("# Example program\n\nNew.\n", encoding="utf-8")
        append(map_path, "\n<!-- touched -->\n")
        git_run(target, "add", "docs/agents/example.md", "docs/skills-map.md")
        code, output = admission_check(target)
        record(code == 1 and "SA7" in output, "H1 stale registry row rejected", f"exit={code}")

    with tempfile.TemporaryDirectory() as tmp:
        target = admission_repo(Path(tmp))
        write_admission(target, row=None)
        map_path = target / "docs/skills-map.md"
        map_path.write_text(
            "| Skill | Reads | Writes / points to | Constraint |\n"
            "| --- | --- | --- | --- |\n<!--\n" + row_text + "-->\n",
            encoding="utf-8",
        )
        git_run(target, "add", "docs/skills-map.md")
        code, output = admission_check(target)
        record(code == 1 and "SA7" in output, "H1 commented registry row rejected", f"exit={code}")

    with tempfile.TemporaryDirectory() as tmp:
        target = admission_repo(Path(tmp))
        legacy = target / ".claude/skills/record-change/SKILL.md"
        legacy.parent.mkdir(parents=True, exist_ok=True)
        legacy.write_text("# legacy\n", encoding="utf-8")
        map_path = target / "docs/skills-map.md"
        map_path.parent.mkdir(parents=True, exist_ok=True)
        map_path.write_text(
            "| Skill | Reads | Writes / points to | Constraint |\n"
            "| --- | --- | --- | --- |\n"
            "| `record-change` (repo skill) | nothing | nothing | legacy |\n",
            encoding="utf-8",
        )
        git_run(target, "add", ".claude/skills/record-change/SKILL.md", "docs/skills-map.md")
        git_run(target, "commit", "-q", "-m", "legacy")
        code, output = admission_check(target)
        record(code == 0 and "skill admission clean" in output, "H1 legacy skill grandfathered", f"exit={code}")

    with tempfile.TemporaryDirectory() as tmp:
        target = admission_repo(Path(tmp))
        map_path = target / "docs/skills-map.md"
        map_path.parent.mkdir(parents=True, exist_ok=True)
        map_path.write_text(
            "| Skill | Reads | Writes / points to | Constraint |\n"
            "| --- | --- | --- | --- |\n"
            "| `ghost-skill` (repo skill) | nothing | nothing | ghost |\n",
            encoding="utf-8",
        )
        git_run(target, "add", "docs/skills-map.md")
        git_run(target, "commit", "-q", "-m", "ghost")
        code, output = admission_check(target)
        record(code == 1 and "SA8" in output, "H1 orphan registry row rejected", f"exit={code}")

    with tempfile.TemporaryDirectory() as tmp:
        target = admission_repo(Path(tmp))
        write_admission(target, skill="# no frontmatter\n")
        baseline = Path(tmp) / "baseline.json"
        run_checker(target, "--write-baseline", str(baseline))
        code, output = run_checker(target, "--baseline", str(baseline), "--warn-only")
        record(code == 1 and "SA4" in output, "H1 not softened by baseline or warn-only", f"exit={code}")

    with tempfile.TemporaryDirectory() as tmp:
        target = admission_repo(Path(tmp))
        write_admission(target, skill=skill_text.replace("\n", "\r\n"))
        code, output = admission_check(target)
        record(code == 1 and "SA4" in output, "H1 CRLF skill rejected as SA4", f"exit={code}")

    with tempfile.TemporaryDirectory() as tmp:
        target = admission_repo(Path(tmp))
        absolute = skill_text.replace(
            "Read `docs/agents/example.md` and follow it.",
            "Read `docs/agents/example.md`. See /Users/tester/notes.md.",
        )
        write_admission(target, skill=absolute)
        code, output = admission_check(target)
        record(code == 1 and "SA5" in output, "H1 absolute local path rejected as SA5", f"exit={code}")

    with tempfile.TemporaryDirectory() as tmp:
        target = admission_repo(Path(tmp))
        legacy = target / ".claude/skills/Foo/SKILL.md"
        legacy.parent.mkdir(parents=True, exist_ok=True)
        legacy.write_text(skill_text.replace("name: example-skill", "name: Foo"), encoding="utf-8")
        git_run(target, "add", ".claude/skills/Foo/SKILL.md")
        git_run(target, "commit", "-q", "-m", "noncanonical")
        code, output = admission_check(target)
        record(code == 1 and "SA1" in output, "H1 tracked non-canonical skill path rejected", f"exit={code}")

    with tempfile.TemporaryDirectory() as tmp:
        target = admission_repo(Path(tmp))
        described = skill_text.replace(
            'description: "Example skill for admission tests."',
            'description: "Runs `docs/agents/planned.md` checks."',
        )
        write_admission(target, skill=described)
        git_run(target, "commit", "-q", "-m", "admit")
        planned = target / "docs/agents/planned.md"
        planned.write_text("# Planned\n", encoding="utf-8")
        map_path = target / "docs/skills-map.md"
        map_path.write_text(
            "| Skill | Reads | Writes / points to | Constraint |\n"
            "| --- | --- | --- | --- |\n"
            "| `example-skill` (repo skill) | `docs/agents/planned.md` | nothing | thin pointer |\n",
            encoding="utf-8",
        )
        git_run(target, "add", "docs/agents/planned.md", "docs/skills-map.md")
        code, output = admission_check(target)
        record(code == 1 and "SA8" in output, "H1 SA8 compares the body pointer, not the description", f"exit={code}")

    with tempfile.TemporaryDirectory() as tmp:
        target = admission_repo(Path(tmp))
        write_admission(target)
        git_run(target, "commit", "-q", "-m", "admit")
        git_run(target, "rm", "-q", ".claude/skills/example-skill/SKILL.md")
        code, output = admission_check(target)
        record(code == 1 and "SA2" in output, "H1 tracked skill deletion rejected", f"exit={code}")

    with tempfile.TemporaryDirectory() as tmp:
        target = admission_repo(Path(tmp))
        write_admission(target, skill="# no frontmatter\n")
        code, output = run_checker(target, "--rules", "H1")
        record(code == 1 and "SA4" in output, "H1 --rules H1 reports the same admission failure", f"exit={code}")

    with tempfile.TemporaryDirectory() as tmp:
        target = admission_repo(Path(tmp))
        write_admission(target, skill="﻿" + skill_text)
        code, output = admission_check(target)
        record(code == 1 and "SA4" in output, "H1 BOM-prefixed skill rejected", f"exit={code}")

    def fixture_repo(tmp: Path) -> Path:
        target = tmp / "repo"
        shutil.copytree(FIXTURE, target)
        (target / "tools").mkdir(exist_ok=True)
        shutil.copy2(CHECKER, target / "tools/check-docs.py")
        for name in ("lint.sh", "lint-swift.sh", "lint-semgrep.sh", "lint-common.sh"):
            lint = target / "tools" / name
            shutil.copy2(ROOT / "tools" / name, lint)
            lint.chmod(0o755)
        for name in (".swiftlint.yml", ".semgrep.yml"):
            shutil.copy2(ROOT / name, target / name)
        static = target / "tools/check-static.sh"
        static.write_text("#!/usr/bin/env bash\nexit 0\n", encoding="utf-8")
        static.chmod(0o755)
        (target / ".githooks").mkdir(exist_ok=True)
        for hook in ("pre-commit", "pre-merge-commit"):
            shutil.copy2(ROOT / ".githooks" / hook, target / ".githooks" / hook)
            (target / ".githooks" / hook).chmod(0o755)
        git_run(target, "init", "-q")
        git_run(target, "config", "core.hooksPath", ".githooks")
        git_run(target, "add", ".")
        git_run(target, "commit", "-q", "-m", "base")
        return target

    with tempfile.TemporaryDirectory() as tmp:
        target = fixture_repo(Path(tmp))
        write_admission(target)
        append(target / "docs/README.md", "\nSee [agents/example.md](agents/example.md) and [skills-map.md](skills-map.md).\n")
        git_run(target, "add", "docs/README.md")
        code, output = run_hook(target, "pre-commit")
        record(code == 0 and "[OK]" in output, "H1 real pre-commit hook accepts admission", f"exit={code}")

    with tempfile.TemporaryDirectory() as tmp:
        target = fixture_repo(Path(tmp))
        write_admission(target)
        code, output = run_hook(target, "pre-commit")
        record(code == 1 and "DOC004" in output, "H1 real hook blocks an unregistered page", f"exit={code}")

    with tempfile.TemporaryDirectory() as tmp:
        target = admission_repo(Path(tmp))
        (target / "tools").mkdir()
        shutil.copy2(CHECKER, target / "tools/check-docs.py")
        (target / ".githooks").mkdir()
        shutil.copy2(ROOT / ".githooks/pre-merge-commit", target / ".githooks/pre-merge-commit")
        (target / ".githooks/pre-merge-commit").chmod(0o755)
        git_run(target, "config", "core.hooksPath", ".githooks")
        git_run(target, "add", "tools/check-docs.py", ".githooks/pre-merge-commit")
        git_run(target, "commit", "-q", "-m", "tools")
        base = git_run(target, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
        git_run_hooks(target, "checkout", "-q", "-b", "side")
        evil = target / ".claude/commands/evil.md"
        evil.parent.mkdir(parents=True, exist_ok=True)
        evil.write_text("evil\n", encoding="utf-8")
        git_run_hooks(target, "add", ".claude/commands/evil.md")
        git_run_hooks(target, "commit", "-q", "-m", "side")
        git_run_hooks(target, "checkout", "-q", base)
        result = git_run_hooks(target, "merge", "--no-ff", "-m", "merge side", "side")
        record(result.returncode != 0, "H1 pre-merge-commit blocks a bad merge", f"exit={result.returncode}")

    with tempfile.TemporaryDirectory() as tmp:
        target = fixture_repo(Path(tmp))
        checker_path = target / "tools/check-docs.py"
        checker_path.write_text(checker_path.read_text(encoding="utf-8") + "\n# staged\n", encoding="utf-8")
        git_run(target, "add", "tools/check-docs.py")
        checker_path.write_text(checker_path.read_text(encoding="utf-8") + "# worktree\n", encoding="utf-8")
        code, output = run_hook(target, "pre-commit")
        record(code == 1 and "differs from the worktree" in output, "H1 hook refuses staged/worktree checker drift", f"exit={code}")

    rule_page = ROOT / "docs/agents/skill-admission.md"
    checker_text = CHECKER.read_text(encoding="utf-8")
    page_values = {
        key: int(value)
        for key, value in re.findall(
            r"(body_lines|body_chars|description_chars|blob_bytes)=(\d+)",
            rule_page.read_text(encoding="utf-8"),
        )
    }
    constant_names = {
        "body_lines": "SKILL_BODY_MAX_LINES",
        "body_chars": "SKILL_BODY_MAX_CHARS",
        "description_chars": "SKILL_DESCRIPTION_MAX_CHARS",
        "blob_bytes": "SKILL_MAX_BYTES",
    }
    thresholds_ok = True
    for page_key, constant in constant_names.items():
        match = re.search(rf"^{constant} = (\d+)$", checker_text, re.M)
        thresholds_ok = thresholds_ok and match is not None and page_values.get(page_key) == int(match.group(1))
    record(thresholds_ok, "H1 thresholds match the rule page", str(page_values))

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

    total = checks
    print(f"[{'OK' if not failures else 'FAIL'}] {total - len(failures)}/{total} mutation cases passed")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
