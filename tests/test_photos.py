import json
import unittest
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image
from PIL.PngImagePlugin import PngInfo
from pptx import Presentation

from deckstitch.canvas import Picture
from deckstitch.layout import compose_all
from deckstitch.outline import parse
from deckstitch.photos import load_pictures, normalize
from deckstitch.studio import generate, unpack
from deckstitch.theme import Theme


class PhotosTest(unittest.TestCase):
    def setUp(self):
        buffer = BytesIO()
        info = PngInfo()
        info.add_text("source", "internal-data")
        Image.new("RGBA", (400, 200), "#12345688").save(buffer, "PNG", pnginfo=info)
        self.raw = buffer.getvalue()
        self.source = "## 正文\n说明\n![海滩 & 码头](图.png)"
        self.value = {"source": self.source, "assets": {"图.png": normalize(self.raw).uri()}}

    def test_metadata_and_native_picture(self):
        img = normalize(self.raw)
        self.assertNotIn(b"internal-data", img.data)
        self.assertEqual((img.width, img.height), (400, 200))
        deck = Presentation(BytesIO(generate("/api/pptx", self.value)[1]))
        shape = deck.slides[0].shapes[-1]
        self.assertAlmostEqual(shape.width / shape.height, 2, places=2)
        self.assertEqual(shape._element.nvPicPr.cNvPr.get("descr"), "海滩 & 码头")
        html = generate("/api/html", self.value)[1].decode()
        self.assertIn("data:image/png;base64,", html)
        self.assertNotIn("图.png", html)
        self.assertIn("海滩 &amp; 码头", html)

    def test_local_assets_and_editor_scope(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "图.png").write_bytes(self.raw)
            slides = parse(self.source)
            pictures = load_pictures(slides, folder=root)
            page = compose_all(slides, Theme(), pictures)[0]
            self.assertIsInstance(page.elements[-1], Picture)
            with self.assertRaises(ValueError):
                generate("/api/preview", {"source": self.source})
            with self.assertRaises(ValueError):
                load_pictures(parse("# Heading\n![图](../图.png)"), folder=root / "sub")

    def test_editor_document_keeps_notes_and_images(self):
        project = {
            "format": "deckstitch/1",
            "pages": [{"source": self.source, "notes": "现场讲解", "comment": "不要分享"}],
            "assets": self.value["assets"],
        }
        content = unpack(project)
        self.assertNotIn("不要分享", json.dumps(content, ensure_ascii=False))
        self.assertEqual(content["assets"], self.value["assets"])
        self.assertEqual(parse(content["source"])[0].notes, "现场讲解")

    def test_incompatible_content(self):
        for data in ("## a\n- b\n![c](d)", "## a\n![c](d)\n![c](e)", "## a\n![bad]("):
            with self.assertRaises(ValueError):
                parse(data)
