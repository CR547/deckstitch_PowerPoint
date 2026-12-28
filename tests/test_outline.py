import unittest
from pathlib import Path

from deckstitch.outline import parse, split_pages


class OutlineTest(unittest.TestCase):
    def test_sample(self):
        sample = Path(__file__).resolve().parents[1] / "deckstitch/examples/shore.md"
        slides = parse(sample.read_text("utf-8"))
        self.assertEqual([s.kind for s in slides], ["cover", "text", "list", "bars", "quote"])
        self.assertEqual(slides[3].values, (50, 30, 20))
        self.assertIn("实测", slides[3].notes)
        self.assertNotIn("实测", slides[3].body)

    def test_windows_and_bom(self):
        text = "\ufeff# A---Z\r\n --- \r\n## 进度\r\n- 甲 | 13.5％\r\n- 乙 | 0%"
        self.assertEqual(parse(text)[1].values, (13.5, 0))
        self.assertEqual(split_pages(text)[0], "# A---Z")

    def test_rejects_loss_of_content(self):
        for page in [
            "",
            "正文",
            "## a\n## b",
            "## a\n- b\n> c",
            "## a\n- c | 101%",
            "## a\n- b | 20%\n- c",
            "# a\n- b",
            "## a\n" + "- x\n" * 7,
        ]:
            with self.subTest(page=page), self.assertRaisesRegex(ValueError, "第 2 页"):
                parse("# 第一页\n---\n" + page)

    def test_multiline_notes(self):
        slide = parse("## 记录\n??? 甲\n??? 乙\n> 第一行\n> 第二行")[0]
        self.assertEqual(slide.notes, "甲\n乙")
        self.assertEqual(slide.items, ("第一行\n第二行",))
