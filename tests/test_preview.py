import unittest
from xml.etree import ElementTree as ET

from deckstitch.layout import compose_all
from deckstitch.outline import parse
from deckstitch.preview import presentation_html, svg
from deckstitch.theme import Theme


class PreviewTest(unittest.TestCase):
    def test_escaped_self_contained_copy(self):
        pages = compose_all(
            parse("# </title> <x> & $20\n??? 不公开的笔记\n---\n## A\n- B"), Theme()
        )
        root = ET.fromstring(svg(pages[0]))
        self.assertEqual(root.attrib["aria-label"], pages[0].title)
        html = presentation_html(pages).decode()
        self.assertEqual(html.count("<section "), 2)
        self.assertNotIn("<x>", html)
        self.assertIn("&lt;x&gt; &amp; $20", html)
        self.assertNotIn("不公开的笔记", html)
        self.assertNotIn(" src=", html)
