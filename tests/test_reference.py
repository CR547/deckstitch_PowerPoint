import unittest
from collections import Counter
from io import BytesIO

from PIL import Image, ImageDraw

from deckstitch.layout import compose_all
from deckstitch.outline import parse
from deckstitch.powerpoint import powerpoint
from deckstitch.reference import derive, inspect_reference
from deckstitch.theme import Theme, contrast


def sample(format):
    image = Image.new("RGB", (640, 360), "#FAF7EF")
    pen = ImageDraw.Draw(image)
    pen.rectangle((328, 40, 614, 339), fill="#CEE1DB")
    pen.ellipse((425, 112, 475, 162), fill="#F56037")
    pen.rectangle((330, 217, 614, 339), fill="#087A80")
    pen.rectangle((40, 130, 220, 145), fill="#102F38")
    data = BytesIO()
    if format == "PDF":
        image.save(
            data, format, save_all=True, append_images=[Image.new("RGB", image.size, "#0A2021")]
        )
    else:
        image.save(data, format)
    return data.getvalue()


class ReferenceTest(unittest.TestCase):
    def test_small_highlight_survives(self):
        for fmt in ("PNG", "JPEG", "WEBP", "PDF"):
            with self.subTest(fmt=fmt):
                res = inspect_reference(sample(fmt))
                col = res["theme"]
                self.assertGreater(int(col["accent"][1:3], 16), 220)
                self.assertGreaterEqual(contrast(col["paper"], col["ink"]), 4.5)

    def test_pptx_slide_and_face(self):
        style = Theme(motif="coast")
        deck = powerpoint(compose_all(parse("# 海岸\n---\n## 结尾\n> 余音"), style))
        one = inspect_reference(deck)
        self.assertEqual(one["fonts"], ["Microsoft YaHei"])
        self.assertEqual(one["total"], 2)
        for role in ("ink", "paper", "sea", "accent"):
            self.assertEqual(one["theme"][role], getattr(style, role))
        self.assertEqual(inspect_reference(deck, 2)["theme"]["paper"], style.ink)
        with self.assertRaisesRegex(ValueError, "2 页"):
            inspect_reference(deck, 3)

    def test_monochrome_references_always_yield_readable_type(self):
        for level in range(256):
            grey = "#" + f"{level:02X}" * 3
            theme, _ = derive(Counter({grey: 1}), grey)
            self.assertGreaterEqual(contrast(theme["ink"], grey), 4.5)

    def test_choose_pdf_page(self):
        res = inspect_reference(sample("PDF"), 2)
        self.assertEqual(res["total"], 2)
        self.assertGreater(contrast(res["theme"]["paper"], "#FFFFFF"), 10)

    def test_unsupported_or_invalid(self):
        for data in (b"text", b"PK broken", b"%PDF-invalid"):
            with self.subTest(data=data), self.assertRaises(ValueError):
                inspect_reference(data)
        with self.assertRaises(ValueError):
            inspect_reference(sample("PNG"), 2)
