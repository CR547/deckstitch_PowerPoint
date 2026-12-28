import unittest
from pathlib import Path

from deckstitch.canvas import HEIGHT, WIDTH, Text, wrap
from deckstitch.layout import compose_all
from deckstitch.outline import parse
from deckstitch.theme import STYLES, Theme, contrast, readable_on


class LayoutTest(unittest.TestCase):
    def test_every_preset_fits(self):
        text = (Path(__file__).parents[1] / "deckstitch/examples/shore.md").read_text("utf-8")
        for name, preset in STYLES.items():
            pages = compose_all(parse(text), Theme.load(preset))
            for page in pages:
                for el in page.elements:
                    if isinstance(el, Text):
                        self.assertLessEqual(el.x + el.width, WIDTH, name)
                        self.assertLessEqual(el.y + len(el.lines) * el.leading, HEIGHT, name)
                        self.assertGreaterEqual(contrast(el.color, page.background), 4.5)
                    elif el.kind == "polygon":
                        for x, y in el.points:
                            self.assertTrue(0 <= x <= WIDTH and 0 <= y <= HEIGHT)
                    else:
                        x, y, w, h = el.points
                        self.assertTrue(0 <= x < x + w <= WIDTH and 0 <= y < y + h <= HEIGHT)

    def test_stops_when_copy_will_not_fit(self):
        with self.assertRaisesRegex(ValueError, "第 2 页.*正文"):
            compose_all(parse("# A\n---\n## B\n" + "数据" * 700), Theme())

    def test_punctuation_and_words(self):
        self.assertEqual(wrap("海边你好，夏天", 4.1), ["海边你", "好，夏天"])
        self.assertEqual(wrap("Forest trip", 5), ["Forest", "trip"])
        self.assertEqual(
            "".join(wrap("abcdefghijklmnopqrstuvwxyz", 3)), "abcdefghijklmnopqrstuvwxyz"
        )

    def test_unusable_colours_and_font(self):
        self.assertEqual(readable_on("#111111"), "#FFFFFF")
        for invalid in [{"paper": "#102F38"}, {"font": "bad<name>"}, {"sea": "red"}, {"ink": None}]:
            with self.assertRaises(ValueError):
                Theme.load(invalid)
