#!/usr/bin/env python3
"""Read-only harness metrics collector.

The audit reads the repository; it never writes. ``audit.sh`` owns output
paths, scoring and publishing. Reuse ``tools/check-docs.py --json`` instead of
reimplementing the docs rules.

Usage:
    python3 -I tools/harness/audit.py --json
    python3 -I tools/harness/audit.py instructions
    python3 -I tools/harness/audit.py all --with-tools
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import date
from pathlib import Path

SKIP_DIRS = {".git", ".device-state", ".claude", "node_modules", "DerivedData", ".build"}
PROJECT_DIRS = ("Duiyi", "DuiyiTests", "DuiyiUITests")
EXPECTED_MODULES = (
    "Duiyi/App",
    "Duiyi/Domain",
    "Duiyi/DesignSystem",
    "Duiyi/Features",
    "Duiyi/Services",
)
DOMAIN_BANNED = (
    "SwiftUI",
    "Speech",
    "AVFAudio",
    "AVFoundation",
    "Translation",
    "SwiftData",
    "FoundationModels",
)
FEATURE_BANNED = ("Speech", "AVFAudio", "AVFoundation", "SwiftData")
DESIGNSYSTEM_BANNED = ("Services", "Features")
IMPORT_RE = re.compile(r"^\s*import\s+([A-Za-z_][A-Za-z0-9_]*)", re.MULTILINE)
LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
RESEARCH_FIELDS = ("Date", "Class", "Question", "Confidence", "Evidence")
ABSOLUTE_PATH_RE = re.compile(r"/(?:Users|home)/[A-Za-z0-9_-][A-Za-z0-9._-]*")


def rel(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def line_count(path: Path) -> int:
    text = read_text(path)
    return 0 if not text else text.count("\n") + (0 if text.endswith("\n") else 1)


def iter_files(root: Path, suffixes: tuple[str, ...], dirs: tuple[str, ...] | None = None):
    bases = [root / name for name in dirs] if dirs else [root]
    for base in bases:
        if not base.is_dir():
            continue
        for path in base.rglob("*"):
            if not path.is_file() or path.suffix not in suffixes:
                continue
            if any(part in SKIP_DIRS for part in path.parts):
                continue
            yield path


def git(root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True,
        text=True,
    )
    return result.stdout.strip() if result.returncode == 0 else ""


def repo_metrics(root: Path) -> dict:
    sha = git(root, "rev-parse", "HEAD") or ""
    branch = git(root, "rev-parse", "--abbrev-ref", "HEAD") or ""
    status = git(root, "status", "--short")
    worktrees = [line for line in git(root, "worktree", "list").splitlines() if line.strip()]
    return {
        "sha": sha,
        "short_sha": sha[:7],
        "branch": branch,
        "dirty": bool(status),
        "worktrees": len(worktrees),
    }


def local_link_is_missing(root: Path, target: str) -> bool:
    value = target.split("#", 1)[0].strip()
    if not value or value.startswith(("http://", "https://", "mailto:")):
        return False
    if value.startswith("/"):
        return True
    return not (root / value).exists()


def instructions_metrics(root: Path, thresholds: dict) -> dict:
    entry = root / "AGENTS.md"
    index = root / "docs/README.md"
    entry_text = read_text(entry)
    links = [target for target in LINK_RE.findall(entry_text)]
    missing_links = [target for target in links if local_link_is_missing(root, target)]

    expected = [root / module / "AGENTS.md" for module in EXPECTED_MODULES]
    expected.append(root / "tools/AGENTS.md")
    found = [rel(root, path) for path in expected if path.is_file()]
    missing = [rel(root, path) for path in expected if not path.is_file()]

    skills = sorted((root / ".claude/skills").glob("*/SKILL.md"))
    skills_map = read_text(root / "docs/skills-map.md")
    registry_rows = re.findall(r"^\| `[^`]+` \(repo skill\) \|", skills_map, re.MULTILINE)

    module_over_budget = []
    for path in expected:
        if path.is_file() and line_count(path) > thresholds["module_agents_max_lines"]:
            module_over_budget.append(rel(root, path))

    return {
        "root_agents": {
            "path": "AGENTS.md",
            "lines": line_count(entry),
            "bytes": len(entry_text.encode("utf-8")),
            "budget": thresholds["root_agents_max_lines"],
            "budget_ok": line_count(entry) <= thresholds["root_agents_max_lines"],
        },
        "docs_index": {
            "path": "docs/README.md",
            "lines": line_count(index),
            "bytes": len(read_text(index).encode("utf-8")),
            "budget": thresholds["docs_index_max_lines"],
            "budget_ok": line_count(index) <= thresholds["docs_index_max_lines"],
        },
        "router_links": {"total": len(links), "missing": missing_links},
        "module_agents": {
            "found": found,
            "missing": missing,
            "over_budget": module_over_budget,
        },
        "release_route": (root / "docs/agents/release.md").is_file(),
        "external_tool_manifest": any(
            (root / path).exists()
            for path in (".mcp.json", ".claude/settings.json", ".claude/settings.local.json")
        ),
        "skills": {
            "tracked": [rel(root, path) for path in skills],
            "count": len(skills),
            "registry_rows": len(registry_rows),
        },
    }


def swift_metrics(root: Path, thresholds: dict) -> dict:
    files = sorted(iter_files(root, (".swift",), PROJECT_DIRS))
    by_dir: Counter[str] = Counter()
    file_lines: dict[Path, int] = {}
    for path in files:
        by_dir[path.relative_to(root).parts[0]] += 1
        file_lines[path] = line_count(path)

    largest = []
    for path in sorted(file_lines, key=lambda item: (-file_lines[item], rel(root, item)))[:10]:
        text = read_text(path)
        largest.append(
            {
                "path": rel(root, path),
                "lines": file_lines[path],
                "funcs": len(re.findall(r"\bfunc\s+[A-Za-z_]", text)),
                "types": len(
                    re.findall(r"\b(?:struct|class|enum|actor|protocol)\s+[A-Za-z_]", text)
                ),
            }
        )

    banned = []
    for path in files:
        rp = rel(root, path)
        imports = set(IMPORT_RE.findall(read_text(path)))
        if rp.startswith("Duiyi/Domain/") and imports.intersection(DOMAIN_BANNED):
            banned.append({"path": rp, "imports": sorted(imports.intersection(DOMAIN_BANNED))})
        if rp.startswith("Duiyi/Features/") and imports.intersection(FEATURE_BANNED):
            banned.append({"path": rp, "imports": sorted(imports.intersection(FEATURE_BANNED))})
        if rp.startswith("Duiyi/DesignSystem/") and imports.intersection(DESIGNSYSTEM_BANNED):
            banned.append(
                {"path": rp, "imports": sorted(imports.intersection(DESIGNSYSTEM_BANNED))}
            )

    pbxproj = read_text(root / "Duiyi.xcodeproj/project.pbxproj")
    lint = {
        "swiftlint": (root / ".swiftlint.yml").is_file(),
        "semgrep": (root / ".semgrep.yml").is_file(),
        "swiftformat": (root / ".swiftformat").is_file(),
        "clang_format": (root / ".clang-format").is_file(),
    }
    xcstrings = root / "Duiyi/Localizable.xcstrings"
    try:
        keys = len(json.loads(read_text(xcstrings)).get("strings", {}))
    except json.JSONDecodeError:
        keys = 0

    return {
        "swift_files": len(files),
        "loc": sum(file_lines.values()),
        "by_directory": dict(sorted(by_dir.items())),
        "largest": largest,
        "over_max_lines": [
            item["path"] for item in largest if item["lines"] > thresholds["max_prod_file_lines"]
        ],
        "banned_imports": banned,
        "lint": lint,
        "architecture_gate": (root / "tools/check-architecture.py").is_file()
        and "check-architecture.py" in read_text(root / "tools/check-static.sh"),
        "warnings_as_errors": "SWIFT_TREAT_WARNINGS_AS_ERRORS = YES" in pbxproj,
        "todo_fixme": sum(
            len(re.findall(r"\b(?:TODO|FIXME)\b", read_text(path))) for path in files
        ),
        "xcstrings_keys": keys,
    }


def research_header(path: Path) -> dict:
    fields: dict[str, str] = {}
    for line in read_text(path).splitlines():
        match = re.match(r"^>\s*([A-Za-z]+):\s*(.+)$", line)
        if match:
            fields[match.group(1)] = match.group(2).strip()
    return fields


def docs_metrics(root: Path, thresholds: dict) -> dict:
    files = sorted(iter_files(root, (".md",)))
    layers: Counter[str] = Counter()
    for path in files:
        rp = rel(root, path)
        if rp.startswith("docs/research/"):
            layers["research"] += 1
        elif rp.startswith("docs/specs/"):
            layers["specs"] += 1
        elif rp.startswith("docs/changes/archive/"):
            layers["changes_archive"] += 1
        elif rp.startswith("docs/changes/"):
            layers["changes"] += 1
        elif rp.startswith("docs/archive/"):
            layers["archive"] += 1
        elif rp.startswith("docs/agents/"):
            layers["agents"] += 1
        elif rp.startswith("docs/"):
            layers["docs"] += 1
        else:
            layers["root"] += 1

    largest = [
        {"path": rel(root, path), "lines": line_count(path)}
        for path in sorted(files, key=lambda item: (-line_count(item), rel(root, item)))[:10]
    ]

    research = sorted((root / "docs/research").glob("*.md"))
    research_missing = []
    for path in research:
        if path.name == "README.md":
            continue
        fields = research_header(path)
        missing = [field for field in RESEARCH_FIELDS if field not in fields]
        if missing:
            research_missing.append({"path": rel(root, path), "missing": missing})

    specs = sorted((root / "docs/specs").glob("*.md"))
    spec_over_budget = [
        rel(root, path)
        for path in specs
        if line_count(path) > thresholds["spec_max_lines"]
    ]

    archive_manifest = root / "docs/changes/archive/manifest.json"
    try:
        archive_entries = len(json.loads(read_text(archive_manifest)))
    except (json.JSONDecodeError, TypeError):
        archive_entries = 0

    facts = {}
    try:
        facts = json.loads(read_text(root / "tools/doc-facts.json"))
    except json.JSONDecodeError:
        pass
    conflicts = facts.get("conflicts", [])
    open_conflicts = [item for item in conflicts if item.get("status") == "open"]
    manual_probes = [
        item.get("id")
        for item in facts.get("facts", [])
        if item.get("probe", {}).get("kind") == "manual"
    ]
    expired = []
    today = date.today().isoformat()
    for item in open_conflicts:
        review_by = item.get("review_by")
        if review_by and review_by < today:
            expired.append(item.get("id"))

    checker = checker_metrics(root)
    absolute_paths = []
    for path in files:
        if ABSOLUTE_PATH_RE.search(read_text(path)):
            absolute_paths.append(rel(root, path))

    return {
        "markdown_files": len(files),
        "by_layer": dict(sorted(layers.items())),
        "largest": largest,
        "research": {
            "pages": len([path for path in research if path.name != "README.md"]),
            "missing_header_fields": research_missing,
        },
        "specs": {"count": len(specs), "over_budget": spec_over_budget},
        "archive_manifest_entries": archive_entries,
        "conflicts": {
            "open": len(open_conflicts),
            "manual_probes": len(manual_probes),
            "expired": expired,
        },
        "checker": checker,
        "absolute_paths": absolute_paths,
    }


def checker_metrics(root: Path) -> dict:
    checker = root / "tools/check-docs.py"
    if not checker.is_file():
        return {"available": False, "total": None, "counts": {}, "exit": None}
    result = subprocess.run(
        [sys.executable, "-I", str(checker), "--root", str(root), "--json"],
        capture_output=True,
        text=True,
    )
    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError:
        return {
            "available": True,
            "total": None,
            "counts": {},
            "exit": result.returncode,
            "error": "checker did not return JSON",
        }
    return {
        "available": True,
        "total": payload.get("total"),
        "new": len(payload.get("new", [])),
        "counts": payload.get("counts", {}),
        "exit": result.returncode,
    }


def tests_metrics(root: Path, prod_loc: int) -> dict:
    unit_files = sorted(iter_files(root, (".swift",), ("DuiyiTests",)))
    ui_files = sorted(iter_files(root, (".swift",), ("DuiyiUITests",)))
    unit_declarations = sum(
        len(re.findall(r"^\s*@Test\b", read_text(path), re.MULTILINE)) for path in unit_files
    )
    ui_tests = sum(
        len(re.findall(r"\bfunc\s+test[A-Za-z0-9_]*\s*\(", read_text(path)))
        for path in ui_files
    )
    test_files = unit_files + ui_files
    largest = [
        {"path": rel(root, path), "lines": line_count(path)}
        for path in sorted(test_files, key=lambda item: (-line_count(item), rel(root, item)))[:10]
    ]
    test_loc = sum(line_count(path) for path in test_files)
    workflows = sorted((root / ".github/workflows").glob("*.y*ml")) if (root / ".github/workflows").is_dir() else []
    pbxproj = read_text(root / "Duiyi.xcodeproj/project.pbxproj")
    wrappers = [
        name
        for name in ("tools/test-unit.sh", "tools/test-ui.sh", "tools/test-tools.sh")
        if (root / name).is_file()
    ]
    return {
        "unit_declarations": unit_declarations,
        "ui_tests": ui_tests,
        "unit_files": len(unit_files),
        "ui_files": len(ui_files),
        "largest": largest,
        "test_loc": test_loc,
        "prod_loc": prod_loc,
        "test_to_prod_loc": round(test_loc / prod_loc, 2) if prod_loc else None,
        "ci_workflows": [rel(root, path) for path in workflows],
        "test_plan": sorted(rel(root, path) for path in root.rglob("*.xctestplan")),
        "coverage_enabled": "enableCodeCoverage" in pbxproj,
        "wrappers": wrappers,
    }


def doc_code_metrics(root: Path, docs: dict, code: dict, tests: dict) -> dict:
    facts = {}
    try:
        facts = json.loads(read_text(root / "tools/doc-facts.json"))
    except json.JSONDecodeError:
        pass
    manual = [
        item.get("id")
        for item in facts.get("facts", [])
        if item.get("probe", {}).get("kind") == "manual"
    ]
    checker_counts = docs.get("checker", {}).get("counts", {})
    return {
        "checker_total": docs.get("checker", {}).get("total"),
        "doc012": checker_counts.get("DOC012", 0),
        "doc013": checker_counts.get("DOC013", 0),
        "doc018": checker_counts.get("DOC018", 0),
        "manual_probes": manual,
        "unit_declarations": tests.get("unit_declarations"),
        "ui_tests": tests.get("ui_tests"),
        "conflicts_open": docs.get("conflicts", {}).get("open"),
        "conflicts_expired": docs.get("conflicts", {}).get("expired"),
        "banned_imports": len(code.get("banned_imports", [])),
    }


def verification_metrics(root: Path, with_tools: bool) -> dict:
    static = subprocess.run(
        ["bash", str(root / "tools/check-static.sh")],
        capture_output=True,
        text=True,
    )
    result = {
        "static_pass": static.returncode == 0,
        "static_exit": static.returncode,
        "pre_commit_runs_lint": "tools/lint.sh" in read_text(root / ".githooks/pre-commit"),
        "test_tools_pass": None,
    }
    if with_tools:
        tools = subprocess.run(
            ["bash", str(root / "tools/test-tools.sh")],
            capture_output=True,
            text=True,
        )
        result["test_tools_pass"] = tools.returncode == 0
        result["test_tools_exit"] = tools.returncode
    return result


def collect(root: Path, thresholds: dict, with_tools: bool, scope: str) -> dict:
    data: dict = {"version": 1, "repo": repo_metrics(root)}
    docs = docs_metrics(root, thresholds)
    code = swift_metrics(root, thresholds)
    tests = tests_metrics(root, code["loc"])
    data["instructions"] = instructions_metrics(root, thresholds)
    data["code"] = code
    data["docs"] = docs
    data["tests"] = tests
    data["doc_code"] = doc_code_metrics(root, docs, code, tests)
    data["verification"] = verification_metrics(root, with_tools)

    if scope != "all":
        keep = {
            "instructions": ("instructions",),
            "code": ("code",),
            "docs": ("docs",),
            "tests": ("tests",),
            "doc-code": ("doc_code",),
        }.get(scope, ())
        data = {
            "version": 1,
            "repo": data["repo"],
            **{key: data[key] for key in keep},
        }
    return data


def print_human(data: dict) -> None:
    repo = data["repo"]
    print(f"repo: {repo['short_sha']} ({repo['branch']}), dirty={repo['dirty']}, worktrees={repo['worktrees']}")
    for key in ("instructions", "code", "docs", "tests", "doc_code", "verification"):
        if key not in data:
            continue
        value = data[key]
        if key == "instructions":
            print(
                "instructions: "
                f"root={value['root_agents']['lines']}/{value['root_agents']['budget']} lines, "
                f"index={value['docs_index']['lines']}/{value['docs_index']['budget']}, "
                f"missing_modules={len(value['module_agents']['missing'])}, "
                f"missing_links={len(value['router_links']['missing'])}"
            )
        elif key == "code":
            print(
                "code: "
                f"{value['swift_files']} files / {value['loc']} lines, "
                f"lint={value['lint']}, banned_imports={len(value['banned_imports'])}"
            )
        elif key == "docs":
            print(
                "docs: "
                f"{value['markdown_files']} pages, "
                f"missing_research_headers={len(value['research']['missing_header_fields'])}, "
                f"checker={value['checker']['total']}, "
                f"conflicts={value['conflicts']['open']}"
            )
        elif key == "tests":
            print(
                "tests: "
                f"{value['unit_declarations']} unit / {value['ui_tests']} UI, "
                f"ratio={value['test_to_prod_loc']}, ci={bool(value['ci_workflows'])}"
            )
        elif key == "doc_code":
            print(
                "doc-code: "
                f"checker={value['checker_total']}, "
                f"manual_probes={len(value['manual_probes'])}, "
                f"expired_conflicts={value['conflicts_expired']}"
            )
        elif key == "verification":
            print(
                "verification: "
                f"static={value['static_pass']}, "
                f"test_tools={value['test_tools_pass']}, "
                f"pre_commit_lint={value['pre_commit_runs_lint']}"
            )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Read-only harness audit metrics")
    parser.add_argument(
        "scope",
        nargs="?",
        default="all",
        choices=("all", "instructions", "code", "docs", "tests", "doc-code"),
    )
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--rubric", type=Path, default=Path(__file__).resolve().parent / "rubric.json")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--with-tools", action="store_true")
    args = parser.parse_args(argv)

    root = args.root.expanduser().resolve()
    if not (root / "AGENTS.md").is_file() or not (root / "tools/check-docs.py").is_file():
        print(f"[FAIL] not a mybuddy root: {root}", file=sys.stderr)
        return 2
    try:
        thresholds = json.loads(read_text(args.rubric))["thresholds"]
    except (OSError, json.JSONDecodeError, KeyError) as exc:
        print(f"[FAIL] cannot read rubric: {exc}", file=sys.stderr)
        return 2

    data = collect(root, thresholds, args.with_tools, args.scope)
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print_human(data)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
