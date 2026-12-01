"""Tests for the architecture boundary gate.

Run with:
    python3 -I -m unittest discover -s tools/tests -p 'test_*.py'
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "tools" / "check-architecture.py"


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def make_repo(directory: Path) -> Path:
    write(directory / "AGENTS.md", "# router\n")
    write(directory / "Duiyi/Domain/Model.swift", "import Foundation\n\nstruct Model {}\n")
    write(
        directory / "Duiyi/Features/A/AVM.swift",
        "final class AViewModel {}\n",
    )
    write(
        directory / "Duiyi/Features/B/BView.swift",
        "import SwiftUI\n\nstruct BView {}\n",
    )
    write(directory / "Duiyi/Services/S.swift", "import Foundation\n")
    write(directory / "Duiyi/DesignSystem/D.swift", "import SwiftUI\n")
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
    return directory


def run(root: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-I", str(SCRIPT), "--root", str(root)],
        capture_output=True,
        text=True,
        env={**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1"},
    )


class ArchitectureGateTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        make_repo(self.tmp)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_clean_fixture_passes(self) -> None:
        result = run(self.tmp)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("PASS", result.stdout)

    def test_domain_banned_import_fails(self) -> None:
        write(self.tmp / "Duiyi/Domain/Bad.swift", "import SwiftUI\n")

        result = run(self.tmp)

        self.assertEqual(result.returncode, 1)
        self.assertIn("Domain must not import SwiftUI", result.stderr)

    def test_features_translation_outside_host_fails(self) -> None:
        write(self.tmp / "Duiyi/Features/A/Bad.swift", "@preconcurrency import Translation\n")

        result = run(self.tmp)

        self.assertEqual(result.returncode, 1)
        self.assertIn("Translation is allowed only", result.stderr)

    def test_features_cross_view_model_fails(self) -> None:
        write(
            self.tmp / "Duiyi/Features/B/Bad.swift",
            "struct Bad { let vm = AViewModel() }\n",
        )

        result = run(self.tmp)

        self.assertEqual(result.returncode, 1)
        self.assertIn("another Feature's ViewModel AViewModel", result.stderr)

    def test_comment_and_string_references_are_ignored(self) -> None:
        write(
            self.tmp / "Duiyi/Features/B/Bad.swift",
            "// AViewModel is mentioned here\nstruct Bad { let name = \"AViewModel\" }\n",
        )

        result = run(self.tmp)

        self.assertEqual(result.returncode, 0, result.stderr)

    def test_services_and_designsystem_view_model_refs_fail(self) -> None:
        write(self.tmp / "Duiyi/Services/Bad.swift", "let vm = AViewModel()\n")
        write(self.tmp / "Duiyi/DesignSystem/Bad.swift", "let vm = AViewModel()\n")

        result = run(self.tmp)

        self.assertEqual(result.returncode, 1)
        self.assertIn("Services references Feature ViewModel AViewModel", result.stderr)
        self.assertIn("DesignSystem references Feature ViewModel AViewModel", result.stderr)

    def test_new_staged_file_over_ratchet_fails(self) -> None:
        write(self.tmp / "Duiyi/Features/B/Large.swift", "\n".join("let x = 1" for _ in range(801)) + "\n")
        subprocess.run(["git", "add", "Duiyi/Features/B/Large.swift"], cwd=self.tmp, check=True)

        result = run(self.tmp)

        self.assertEqual(result.returncode, 1)
        self.assertIn("ratchet is 800", result.stderr)


if __name__ == "__main__":
    unittest.main()
