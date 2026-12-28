import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

from deckstitch.__main__ import bundled_workflow

REPO = Path(__file__).resolve().parents[1]


class UpstreamIntegrationTest(unittest.TestCase):
    def test_exact_workflow_lock(self):
        result = subprocess.run(
            [sys.executable, str(REPO / "scripts/verify_parity.py")],
            cwd=REPO,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["commit"], "490a1557efe116d19f27e7ef620ee2bb8d954139")
        self.assertEqual(report["files"], 136)
        self.assertEqual(report["status"], "passed")

    def test_original_setup_uses_bundled_runtime(self):
        self.assertEqual(bundled_workflow(["scripts/setup.py", "--check"]), 0)

    def test_original_font_index_entry(self):
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "deckstitch",
                "workflow",
                "skills/font-index/scripts/font_index.py",
                "stats",
            ],
            cwd=REPO,
            capture_output=True,
            text=True,
            encoding="utf-8",
            env={**os.environ, "PYTHONUTF8": "1"},
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        parsed = json.loads(result.stdout)
        self.assertEqual(parsed["tables"]["single"]["families"], 561)
        self.assertEqual(parsed["tables"]["extended"]["families"], 671)

    def test_scripts_cannot_leave_component(self):
        for path in ("../../start.py", "scripts/../../../../outside.py"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                bundled_workflow([path, "--help"])

    def test_both_agent_entry_points_follow_upstream(self):
        root = (REPO / "SKILL.md").read_text("utf-8")
        local = (REPO / ".agents/skills/deckstitch/SKILL.md").read_text("utf-8")
        self.assertIn("skills/ref-to-pptx/SKILL.md", root)
        self.assertIn("complete bundled original Skill", local)


if __name__ == "__main__":
    unittest.main()
