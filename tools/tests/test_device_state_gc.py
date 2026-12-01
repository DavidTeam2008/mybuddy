"""Tests for the .device-state retention script.

Run with:
    python3 -I -m unittest discover -s tools/tests -p 'test_*.py'
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "tools" / "device-state-gc.py"


def run(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-I", str(SCRIPT), "--root", str(root), *args],
        capture_output=True,
        text=True,
    )


class DeviceStateGCTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.runs = self.tmp / ".device-state/fixture-runs"
        self.runs.mkdir(parents=True)
        now = time.time()
        for name, age_days in (("old", 40), ("new", 1)):
            path = self.runs / name
            path.mkdir()
            (path / "artifact.log").write_text("x" * 100, encoding="utf-8")
            os.utime(path, (now - age_days * 86400, now - age_days * 86400))
        self.protected = self.tmp / ".device-state/doc-baseline"
        self.protected.mkdir(parents=True)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_dry_run_lists_without_deleting(self) -> None:
        result = run(self.tmp, "--keep", "1")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("would remove", result.stdout)
        self.assertTrue((self.runs / "old").exists())
        self.assertTrue((self.runs / "new").exists())

    def test_apply_keeps_newest_and_protected_topics(self) -> None:
        result = run(self.tmp, "--apply", "--keep", "1")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((self.runs / "old").exists())
        self.assertTrue((self.runs / "new").exists())
        self.assertTrue(self.protected.exists())

    def test_age_threshold_prunes_old_entry(self) -> None:
        result = run(self.tmp, "--apply", "--keep", "10", "--older-than", "30")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((self.runs / "old").exists())
        self.assertTrue((self.runs / "new").exists())

    def test_protected_and_outside_topics_are_refused(self) -> None:
        protected = run(self.tmp, "--topics", "doc-baseline")
        outside = run(self.tmp, "--topics", "../docs")

        self.assertEqual(protected.returncode, 2)
        self.assertEqual(outside.returncode, 2)
        self.assertTrue(self.protected.exists())

    def test_keep_must_not_be_negative(self) -> None:
        result = run(self.tmp, "--keep", "-1")

        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
