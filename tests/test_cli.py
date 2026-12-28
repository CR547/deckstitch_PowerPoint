import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from deckstitch.studio import ROOT, editor_pages
from deckstitch.theme import STYLES


class CLITest(unittest.TestCase):
    def cli(self, *args):
        return subprocess.run(
            [sys.executable, "-X", "utf8", "-m", "deckstitch", *args],
            cwd=ROOT.parent,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )

    def test_saved_project_and_no_overwrite(self):
        with TemporaryDirectory() as tmp:
            project = Path(tmp) / "现场 记录.deck.json"
            html = Path(tmp) / "试稿.html"
            data = {
                "format": "deckstitch/1",
                "theme": STYLES["苔原"],
                "pages": editor_pages("# 现场\n??? 仅内部可见"),
            }
            project.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            output = self.cli("render", project, "-o", html)
            self.assertEqual(output.returncode, 0, output.stderr)
            text = html.read_text("utf-8")
            self.assertNotIn("仅内部可见", text)
            self.assertIn(STYLES["苔原"]["paper"], text)
            html.write_text("manually edited", encoding="utf-8")
            self.assertNotEqual(self.cli("render", project, "-o", html).returncode, 0)
            self.assertEqual(html.read_text("utf-8"), "manually edited")

    def test_focused_error(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "notes.md"
            path.write_text("# 标题\n---\n正文", encoding="utf-8")
            result = self.cli("outline", path)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("第 2 页", result.stderr)
            self.assertNotIn("Traceback", result.stderr)
