"""Deterministic tests for the SwiftLint/Semgrep gates.

The real linters are replaced with logging stubs; these tests cover file
selection, invocation flags, exit propagation and missing-tool behavior.

Run with:
    python3 -I -m unittest discover -s tools/tests -p 'test_*.py'
"""

from __future__ import annotations

import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LINT = ROOT / "tools" / "lint.sh"
LINT_SWIFT = ROOT / "tools" / "lint-swift.sh"
LINT_SEMGREP = ROOT / "tools" / "lint-semgrep.sh"


def run(
    script: Path,
    cwd: Path,
    *args: str,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    merged = os.environ.copy()
    if env:
        merged.update(env)
    return subprocess.run(
        ["bash", str(script), *args],
        cwd=cwd,
        env=merged,
        text=True,
        capture_output=True,
    )


def write_stub(path: Path, exit_code: int = 0) -> None:
    path.write_text(
        "#!/usr/bin/env bash\n"
        'printf "%s:%s\\n" "$(basename "$0")" "$*" >> "$FAKE_LOG"\n'
        f"exit {exit_code}\n",
        encoding="utf-8",
    )
    path.chmod(0o755)


def make_repo(directory: Path) -> Path:
    subprocess.run(["git", "init", "-q"], cwd=directory, check=True)
    subprocess.run(
        ["git", "config", "user.email", "test@example.com"], cwd=directory, check=True
    )
    subprocess.run(
        ["git", "config", "user.name", "Test"], cwd=directory, check=True
    )
    subprocess.run(
        ["git", "config", "commit.gpgsign", "false"], cwd=directory, check=True
    )
    subprocess.run(
        ["git", "config", "core.hooksPath", "/dev/null"], cwd=directory, check=True
    )
    (directory / "README.md").write_text("fixture\n", encoding="utf-8")
    (directory / ".swiftlint.yml").write_text("only_rules: []\n", encoding="utf-8")
    (directory / ".semgrep.yml").write_text("rules: []\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=directory, check=True)
    subprocess.run(
        ["git", "commit", "-qm", "fixture"], cwd=directory, check=True
    )
    return directory


class LintGateTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        self.log = self.tmp / "lint.log"
        self.log.write_text("", encoding="utf-8")
        write_stub(self.bin / "swiftlint")
        write_stub(self.bin / "semgrep")
        self.env = {
            "PATH": f"{self.bin}:/usr/bin:/bin",
            "FAKE_LOG": str(self.log),
        }

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def make_project(self) -> Path:
        make_repo(self.tmp)
        for name in ("Duiyi", "DuiyiTests", "DuiyiUITests"):
            (self.tmp / name).mkdir()
        return self.tmp

    def log_lines(self) -> list[str]:
        return [
            line
            for line in self.log.read_text(encoding="utf-8").splitlines()
            if line
        ]

    def test_staged_mode_lints_only_staged_swift_files(self) -> None:
        repo = self.make_project()
        staged = repo / "Duiyi" / "Staged.swift"
        staged.write_text("let value = 1\n", encoding="utf-8")
        (repo / "Duiyi" / "Unstaged.swift").write_text(
            "let value = 2\n", encoding="utf-8"
        )
        subprocess.run(["git", "add", "Duiyi/Staged.swift"], cwd=repo, check=True)

        result = run(LINT_SWIFT, repo, "--root", str(repo), "--staged", env=self.env)

        self.assertEqual(result.returncode, 0, result.stderr)
        lines = self.log_lines()
        self.assertEqual(len(lines), 1)
        self.assertIn("swiftlint:lint", lines[0])
        self.assertIn("--strict", lines[0])
        self.assertIn(str(staged), lines[0])
        self.assertNotIn("Unstaged.swift", lines[0])

    def test_changed_mode_includes_untracked_files(self) -> None:
        repo = self.make_project()
        tracked = repo / "Duiyi" / "Tracked.swift"
        tracked.write_text("let value = 1\n", encoding="utf-8")
        subprocess.run(["git", "add", "Duiyi/Tracked.swift"], cwd=repo, check=True)
        subprocess.run(
            ["git", "commit", "-qm", "add tracked"], cwd=repo, check=True
        )
        tracked.write_text("let value = 2\n", encoding="utf-8")
        untracked = repo / "Duiyi" / "New.swift"
        untracked.write_text("let value = 3\n", encoding="utf-8")

        result = run(LINT_SWIFT, repo, "--root", str(repo), "--changed", env=self.env)

        self.assertEqual(result.returncode, 0, result.stderr)
        line = self.log_lines()[0]
        self.assertIn(str(tracked), line)
        self.assertIn(str(untracked), line)

    def test_all_mode_collects_every_project_directory(self) -> None:
        repo = self.make_project()
        for name in ("Duiyi", "DuiyiTests", "DuiyiUITests"):
            (repo / name / "One.swift").write_text("let value = 1\n", encoding="utf-8")

        result = run(LINT_SWIFT, repo, "--root", str(repo), "--all", env=self.env)

        self.assertEqual(result.returncode, 0, result.stderr)
        line = self.log_lines()[0]
        for name in ("Duiyi", "DuiyiTests", "DuiyiUITests"):
            self.assertIn(str(repo / name / "One.swift"), line)

    def test_missing_tool_exits_two_with_hint(self) -> None:
        repo = self.make_project()
        (repo / "Duiyi" / "One.swift").write_text("let value = 1\n", encoding="utf-8")
        empty_bin = self.tmp / "empty-bin"
        empty_bin.mkdir()

        result = run(
            LINT_SWIFT,
            repo,
            "--root",
            str(repo),
            "--all",
            env={"PATH": f"{empty_bin}:/usr/bin:/bin", "FAKE_LOG": str(self.log)},
        )

        self.assertEqual(result.returncode, 2)
        self.assertIn("swiftlint not found", result.stderr)
        self.assertIn("docs/agents/lint.md", result.stderr)

    def test_tool_failure_exit_code_propagates(self) -> None:
        repo = self.make_project()
        (repo / "Duiyi" / "One.swift").write_text("let value = 1\n", encoding="utf-8")
        write_stub(self.bin / "swiftlint", exit_code=7)

        result = run(
            LINT_SWIFT, repo, "--root", str(repo), "--all", env=self.env
        )

        self.assertEqual(result.returncode, 7)

    def test_semgrep_invocation_flags(self) -> None:
        repo = self.make_project()
        (repo / "Duiyi" / "One.swift").write_text("let value = 1\n", encoding="utf-8")

        result = run(
            LINT_SEMGREP, repo, "--root", str(repo), "--all", env=self.env
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        line = self.log_lines()[0]
        self.assertIn("semgrep:scan", line)
        self.assertIn("--config", line)
        self.assertIn("--error", line)
        self.assertIn("--metrics=off", line)
        self.assertIn("--disable-version-check", line)

    def test_orchestrator_runs_both_tools(self) -> None:
        repo = self.make_project()
        (repo / "Duiyi" / "One.swift").write_text("let value = 1\n", encoding="utf-8")

        result = run(LINT, repo, "--root", str(repo), "--all", env=self.env)

        self.assertEqual(result.returncode, 0, result.stderr)
        lines = self.log_lines()
        self.assertEqual(len(lines), 2)
        self.assertTrue(lines[0].startswith("swiftlint:"))
        self.assertTrue(lines[1].startswith("semgrep:"))

    def test_no_staged_swift_files_is_success(self) -> None:
        repo = self.make_project()

        result = run(
            LINT_SWIFT, repo, "--root", str(repo), "--staged", env=self.env
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("no Swift files", result.stdout)
        self.assertEqual(self.log_lines(), [])

    def test_missing_config_exits_two(self) -> None:
        repo = self.make_project()
        (repo / ".swiftlint.yml").unlink()
        (repo / "Duiyi" / "One.swift").write_text("let value = 1\n", encoding="utf-8")

        result = run(
            LINT_SWIFT, repo, "--root", str(repo), "--all", env=self.env
        )

        self.assertEqual(result.returncode, 2)
        self.assertIn("missing .swiftlint.yml", result.stderr)

    def test_pre_commit_runs_the_staged_gate(self) -> None:
        hook = (ROOT / ".githooks" / "pre-commit").read_text(encoding="utf-8")
        self.assertIn("tools/lint.sh", hook)
        self.assertIn("--staged", hook)


class LintPolicyTests(unittest.TestCase):
    def test_swiftlint_config_keeps_the_adoption_rules(self) -> None:
        config = (ROOT / ".swiftlint.yml").read_text(encoding="utf-8")
        for rule in (
            "fatal_error_message",
            "force_cast",
            "force_try",
            "file_length",
            "line_length",
            "trailing_whitespace",
        ):
            self.assertIn(f"  - {rule}\n", config)
        self.assertRegex(config, r"file_length:\n  warning: 1800\n  error: 2200")
        self.assertRegex(config, r"line_length:\n  warning: 340\n  error: 400")

    def test_semgrep_config_keeps_the_red_lines(self) -> None:
        config = (ROOT / ".semgrep.yml").read_text(encoding="utf-8")
        ids = set(re.findall(r"^  - id: (\S+)$", config, re.MULTILINE))
        self.assertEqual(
            ids,
            {
                "mybuddy-swift-no-force-try",
                "mybuddy-swift-no-force-cast",
                "mybuddy-swift-no-fatal-error",
                "mybuddy-swift-no-print",
                "mybuddy-swift-no-main-sync",
                "mybuddy-swift-no-userdefaults-standard",
                "mybuddy-swift-no-unsafe-bitcast",
                "mybuddy-swift-no-unmanaged",
                "mybuddy-swift-no-nonisolated-unsafe",
            },
        )
        self.assertEqual(config.count("severity: ERROR"), len(ids))


if __name__ == "__main__":
    unittest.main()
