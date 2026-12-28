import unittest
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from pptx import Presentation

from deckstitch.canvas import Text
from deckstitch.layout import compose_all
from deckstitch.outline import parse
from deckstitch.powerpoint import powerpoint
from deckstitch.theme import Theme


class NativeSlideTest(unittest.TestCase):
    def test_roundtrip(self):
        text = (Path(__file__).parents[1] / "deckstitch/examples/shore.md").read_text("utf-8")
        canvases = compose_all(parse(text), Theme(motif="coast"))
        data = powerpoint(canvases)
        deck = Presentation(BytesIO(data))
        self.assertEqual(len(deck.slides), len(canvases))
        self.assertEqual(deck.slide_width * 9, deck.slide_height * 16)
        for slide, canvas in zip(deck.slides, canvases):
            self.assertEqual(len(slide.shapes), len(canvas.elements))
            self.assertEqual(slide.notes_slide.notes_text_frame.text, canvas.notes)
            for shape, el in zip(slide.shapes, canvas.elements):
                if isinstance(el, Text):
                    self.assertEqual(shape.text, "\n".join(el.lines))
                    self.assertIn('<a:ea typeface="Microsoft YaHei"', shape.element.xml)
                self.assertGreaterEqual(shape.top, 0)
                self.assertGreaterEqual(shape.left, 0)
                self.assertLessEqual(shape.left + shape.width, deck.slide_width)
                self.assertLessEqual(shape.top + shape.height, deck.slide_height)
        with ZipFile(BytesIO(data)) as archive:
            self.assertIsNone(archive.testzip())
            self.assertFalse(any(p.startswith("ppt/media/") for p in archive.namelist()))
