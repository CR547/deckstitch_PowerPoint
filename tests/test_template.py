import unittest
from copy import deepcopy
from io import BytesIO
from zipfile import ZipFile

from lxml import etree as ET
from pptx import Presentation
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

from deckstitch.template import describe, fill


def make_template():
    deck = Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    box = slide.shapes.add_textbox(Inches(1), Inches(2), Inches(6), Inches(1))
    text = box.text_frame.paragraphs[0]
    for i, label in enumerate(["团队", "报告"]):
        run = text.add_run()
        run.text = label
        run.font.bold = i == 1
        run.font.size = Pt(30)
    slide.notes_slide.notes_text_frame.text = "团队"
    other = deck.slides.add_slide(deck.slide_layouts[6])
    table = other.shapes.add_table(1, 2, Inches(1), Inches(1), Inches(3), Inches(1)).table
    table.cell(0, 0).text = "团队"
    table.cell(0, 1).text = "人数"
    data = BytesIO()
    deck.save(data)
    return data.getvalue()


class TemplateTest(unittest.TestCase):
    def setUp(self):
        self.template = make_template()
        self.change_map = describe(self.template)

    def test_only_selected_slide_and_run_change(self):
        plan = self.change_map
        self.assertEqual([e["original"] for e in plan["entries"]], ["团队", "报告", "团队", "人数"])
        plan["entries"][0]["replacement"] = "研发 & 设计"
        updated = fill(self.template, plan)
        with ZipFile(BytesIO(self.template)) as before, ZipFile(BytesIO(updated)) as after:
            self.assertEqual(after.namelist(), before.namelist())
            differences = [k for k in before.namelist() if before.read(k) != after.read(k)]
            self.assertEqual(differences, ["ppt/slides/slide1.xml"])
        slide = Presentation(BytesIO(updated)).slides[0]
        runs = slide.shapes[0].text_frame.paragraphs[0].runs
        self.assertTrue(runs[1].font.bold)
        self.assertEqual(runs[0].text, "研发 & 设计")
        self.assertEqual(slide.notes_slide.notes_text_frame.text, "团队")

    def test_reordered_slides_keep_their_physical_paths(self):
        stream = BytesIO()
        with ZipFile(BytesIO(self.template)) as src, ZipFile(stream, "w") as dest:
            for part in src.infolist():
                data = src.read(part)
                if part.filename == "ppt/presentation.xml":
                    root = ET.fromstring(data)
                    order = root.find(qn("p:sldIdLst"))
                    order.insert(0, order[-1])
                    data = ET.tostring(root)
                dest.writestr(part, data)
        original = stream.getvalue()
        plan = describe(original)
        self.assertEqual(plan["entries"][1]["original"], "人数")
        plan["entries"][1]["replacement"] = "变更"
        updated = fill(original, plan)
        with ZipFile(BytesIO(original)) as src, ZipFile(BytesIO(updated)) as dest:
            self.assertEqual(
                [n for n in src.namelist() if src.read(n) != dest.read(n)],
                ["ppt/slides/slide2.xml"],
            )
        self.assertEqual(
            Presentation(BytesIO(updated)).slides[0].shapes[0].table.cell(0, 1).text, "变更"
        )

    def test_subset_and_table(self):
        self.change_map["entries"] = [self.change_map["entries"][-1]]
        self.change_map["entries"][0]["replacement"] = "总数"
        deck = Presentation(BytesIO(fill(self.template, self.change_map)))
        self.assertEqual(deck.slides[1].shapes[0].table.cell(0, 1).text, "总数")

    def test_stale_invalid_and_duplicate_entries(self):
        with self.assertRaises(ValueError):
            fill(self.template, self.change_map)
        with self.assertRaises(ValueError):
            fill(self.template + b"changed", self.change_map)
        for update in [
            {"page": 0},
            {"run": 99},
            {"original": "错误"},
            {"replacement": "跨行\n文本"},
        ]:
            plan = deepcopy(self.change_map)
            plan["entries"][0].update(update)
            plan["entries"][1]["replacement"] = "内容"
            with self.assertRaises(ValueError):
                fill(self.template, plan)
        plan = deepcopy(self.change_map)
        plan["entries"].append(plan["entries"][0])
        with self.assertRaises(ValueError):
            fill(self.template, plan)
