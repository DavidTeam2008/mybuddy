"""Tests for the read-only harness audit.

Run with:
    python3 -I -m unittest discover -s tools/tests -p 'test_*.py'
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HARNESS = ROOT / "tools" / "harness"


def load(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, HARNESS / filename)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


audit = load("harness_audit", "audit.py")
score = load("harness_score", "score.py")
publish = load("harness_publish", "publish.py")


def write(path: Path, text: str = "") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def make_repo(directory: Path) -> Path:
    write(
        directory / "AGENTS.md",
        "# router\n\n"
        "[index](docs/README.md) [app](Duiyi/App/AGENTS.md) "
        "[domain](Duiyi/Domain/AGENTS.md) [design](Duiyi/DesignSystem/AGENTS.md) "
        "[features](Duiyi/Features/AGENTS.md) [services](Duiyi/Services/AGENTS.md) "
        "[tools](tools/AGENTS.md)\n",
    )
    write(directory / "docs/README.md", "# docs\n")
    for module in ("App", "Domain", "DesignSystem", "Features", "Services"):
        write(directory / f"Duiyi/{module}/AGENTS.md", f"# {module}\n")
    write(directory / "tools/AGENTS.md", "# tools\n")
    write(directory / ".gitignore", ".device-state/\n")
    write(directory / "Duiyi/App/App.swift", "import Foundation\n\nstruct App {}\n")
    write(directory / "Duiyi/Domain/Model.swift", "import Foundation\n\nstruct Model {}\n")
    write(directory / "DuiyiTests/ModelTests.swift", "import Testing\n\n@Test func model() {}\n")
    write(directory / "DuiyiUITests/AppTests.swift", "import XCTest\n\nfunc testLaunch() {}\n")
    write(directory / ".swiftlint.yml", "only_rules: []\n")
    write(directory / ".semgrep.yml", "rules: []\n")
    write(directory / ".githooks/pre-commit", '#!/usr/bin/env bash\n"$ROOT/tools/lint.sh" --staged\n')
    write(directory / "docs/specs/a.md", "# A Specification\n")
    write(
        directory / "docs/research/r.md",
        "# R\n\n> Status: snapshot\n> Date: 2026-12-01\n> Class: durable\n"
        "> Question: q\n> Confidence: confirmed\n> Evidence: portable\n",
    )
    write(
        directory / "tools/doc-facts.json",
        json.dumps({"facts": [], "conflicts": []}),
    )
    write(
        directory / "tools/check-docs.py",
        "#!/usr/bin/env python3\n"
        "import json\n"
        "print(json.dumps({'total': 0, 'new': [], 'counts': {}}))\n",
    )
    write(directory / "tools/check-static.sh", "#!/usr/bin/env bash\nexit 0\n")
    write(directory / "tools/test-tools.sh", "#!/usr/bin/env bash\nexit 0\n")
    subprocess.run(["git", "init", "-q"], cwd=directory, check=True)
    subprocess.run(
        ["git", "config", "user.email", "test@example.com"], cwd=directory, check=True
    )
    subprocess.run(["git", "config", "user.name", "Test"], cwd=directory, check=True)
    subprocess.run(
        ["git", "config", "commit.gpgsign", "false"], cwd=directory, check=True
    )
    subprocess.run(
        ["git", "config", "core.hooksPath", "/dev/null"], cwd=directory, check=True
    )
    subprocess.run(["git", "add", "."], cwd=directory, check=True)
    subprocess.run(["git", "commit", "-qm", "fixture"], cwd=directory, check=True)
    return directory


class AuditMetricsTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        make_repo(self.tmp)
        self.thresholds = json.loads((HARNESS / "rubric.json").read_text())["thresholds"]

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_collects_all_sections_and_clean_fixture(self) -> None:
        data = audit.collect(self.tmp, self.thresholds, False, "all")

        self.assertEqual(data["instructions"]["module_agents"]["missing"], [])
        self.assertEqual(data["instructions"]["router_links"]["missing"], [])
        self.assertEqual(data["code"]["banned_imports"], [])
        self.assertEqual(data["docs"]["checker"]["total"], 0)
        self.assertEqual(data["tests"]["unit_declarations"], 1)
        self.assertEqual(data["tests"]["ui_tests"], 1)
        self.assertTrue(data["verification"]["static_pass"])

    def test_banned_import_is_reported(self) -> None:
        write(self.tmp / "Duiyi/Domain/Bad.swift", "import SwiftUI\n")

        data = audit.collect(self.tmp, self.thresholds, False, "code")

        self.assertEqual(len(data["code"]["banned_imports"]), 1)
        self.assertEqual(data["code"]["banned_imports"][0]["imports"], ["SwiftUI"])

    def test_missing_module_is_reported(self) -> None:
        (self.tmp / "Duiyi/Domain/AGENTS.md").unlink()

        data = audit.collect(self.tmp, self.thresholds, False, "instructions")

        self.assertIn("Duiyi/Domain/AGENTS.md", data["instructions"]["module_agents"]["missing"])

    def test_research_header_fields_are_checked(self) -> None:
        write(self.tmp / "docs/research/no-header.md", "# No header\n")

        data = audit.collect(self.tmp, self.thresholds, False, "docs")

        self.assertTrue(
            any(
                item["path"] == "docs/research/no-header.md"
                for item in data["docs"]["research"]["missing_header_fields"]
            )
        )

    def test_absolute_path_regex_ignores_docs_examples(self) -> None:
        self.assertIsNone(audit.ABSOLUTE_PATH_RE.search("`/Users/...`, `/home/...`"))
        self.assertIsNotNone(audit.ABSOLUTE_PATH_RE.search("/Users/tanwei/private"))


class ScoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.rubric = json.loads((HARNESS / "rubric.json").read_text())

    def test_clean_metrics_scorecard_and_red_lines(self) -> None:
        metrics = {
            "repo": {"sha": "abc", "short_sha": "abc"},
            "instructions": {
                "root_agents": {"budget_ok": True},
                "docs_index": {"budget_ok": True},
                "module_agents": {"missing": [], "over_budget": []},
                "router_links": {"missing": []},
                "skills": {"count": 1, "registry_rows": 1},
                "release_route": True,
                "external_tool_manifest": True,
            },
            "code": {
                "lint": {"swiftlint": True, "semgrep": True},
                "over_max_lines": [],
                "banned_imports": [],
                "architecture_gate": True,
                "warnings_as_errors": True,
                "todo_fixme": 0,
            },
            "docs": {
                "checker": {"available": True, "total": 0},
                "research": {"missing_header_fields": []},
                "specs": {"over_budget": []},
                "archive_manifest_entries": 1,
                "conflicts": {"open": 1, "expired": []},
                "absolute_paths": [],
            },
            "tests": {
                "wrappers": ["x"],
                "ci_workflows": ["w"],
                "coverage_enabled": True,
                "test_to_prod_loc": 1.0,
                "largest": [],
            },
            "doc_code": {
                "checker_total": 0,
                "conflicts_open": 1,
                "conflicts_expired": [],
                "manual_probes": [],
                "banned_imports": 0,
            },
            "verification": {
                "static_pass": True,
                "pre_commit_runs_lint": True,
                "test_tools_pass": True,
            },
        }

        card = score.scorecard(metrics, self.rubric)

        self.assertEqual(card["grades"]["instructions"], 4)
        self.assertEqual(card["grades"]["verification"], 4)
        self.assertEqual(card["grades"]["scope"], 3)
        self.assertTrue(all(item["ok"] for item in card["red_lines"]))

    def test_red_lines_fail_independently(self) -> None:
        metrics = {
            "doc_code": {"checker_total": 1},
            "verification": {"static_pass": False},
            "docs": {"absolute_paths": ["docs/bad.md"]},
        }

        lines = {item["id"]: item for item in score.red_lines(metrics, self.rubric)}

        self.assertFalse(lines["checker"]["ok"])
        self.assertFalse(lines["static"]["ok"])
        self.assertFalse(lines["absolute-path"]["ok"])

    def test_baseline_grade_diff_is_reported(self) -> None:
        current = {
            "instructions": {"router_links": {"missing": []}},
            "verification": {"static_pass": True, "test_tools_pass": True},
        }
        previous = {"instructions": {"router_links": {"missing": ["x"]}}}

        self.assertNotEqual(score.grades(current, self.rubric), score.grades(previous, self.rubric))


class PublishTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        make_repo(self.tmp)
        self.index = self.tmp / "docs/research/README.md"
        write(
            self.index,
            "## Snapshot records and audits\n\n| Page | Topic | Header |\n| --- | --- | --- |\n",
        )
        subprocess.run(["git", "add", "."], cwd=self.tmp, check=True)
        subprocess.run(["git", "commit", "-qm", "index"], cwd=self.tmp, check=True)
        self.report = self.tmp / ".device-state/report.md"
        write(
            self.report,
            "# Harness audit\n\n> Status: snapshot\n> Class: snapshot\n> Date: 2026-12-02\n"
            "> Provenance: mybuddy@abc\n> Question: q\n> Confidence: confirmed\n> Evidence: portable\n",
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_publish_writes_page_and_index_row(self) -> None:
        code = publish.main(
            ["--root", str(self.tmp), "--report", str(self.report), "--date", "2026-12-02"]
        )

        self.assertEqual(code, 0)
        target = self.tmp / "docs/research/harness-evaluation-2026-12-02.md"
        self.assertTrue(target.is_file())
        self.assertIn("harness-evaluation-2026-12-02.md", self.index.read_text())

    def test_publish_refuses_dirty_tree(self) -> None:
        write(self.tmp / "dirty.txt", "dirty\n")

        code = publish.main(
            ["--root", str(self.tmp), "--report", str(self.report), "--date", "2026-12-02"]
        )

        self.assertEqual(code, 2)
        self.assertFalse((self.tmp / "docs/research/harness-evaluation-2026-12-02.md").exists())

    def test_publish_refuses_missing_header_and_absolute_path(self) -> None:
        write(self.report, "# Harness audit\n\n> Date: 2026-12-02\n")
        code = publish.main(
            ["--root", str(self.tmp), "--report", str(self.report), "--date", "2026-12-02"]
        )
        self.assertEqual(code, 2)

        write(
            self.report,
            "# Harness audit\n\n> Status: snapshot\n> Class: snapshot\n> Date: 2026-12-02\n"
            "> Provenance: mybuddy@abc\n> Question: q\n> Confidence: confirmed\n> Evidence: portable\n"
            "/Users/someone/private\n",
        )
        code = publish.main(
            ["--root", str(self.tmp), "--report", str(self.report), "--date", "2026-12-02"]
        )
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
