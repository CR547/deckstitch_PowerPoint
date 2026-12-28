import json
import threading
import unittest
from http.client import HTTPConnection
from io import BytesIO

from pptx import Presentation

from deckstitch.studio import StudioHandler, ThreadingHTTPServer


class StudioTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), StudioHandler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def fetch(self, url, body=None, **headers):
        client = HTTPConnection(*self.server.server_address, timeout=5)
        self.addCleanup(client.close)
        if body is None:
            client.request("GET", url, headers=headers)
        else:
            raw = body if isinstance(body, bytes) else json.dumps(body).encode()
            client.request("POST", url, raw, {"X-Deckstitch": "studio", **headers})
        response = client.getresponse()
        return response.status, response.read()

    def test_app_and_demo(self):
        for url in ("/", "/studio.css", "/studio.js", "/mark.svg"):
            self.assertEqual(self.fetch(url)[0], 200)
        demo = json.loads(self.fetch("/api/start")[1])
        self.assertEqual(len(demo["pages"]), 5)
        self.assertIn("海浪", demo["pages"][0]["notes"])
        self.assertNotIn("海浪", demo["pages"][0]["source"])

    def test_preview_export_and_reread(self):
        data = {"source": "# 藏书票\n??? 私密备注\n---\n## 第二页\n- 成功"}
        preview = json.loads(self.fetch("/api/preview", data)[1])
        self.assertEqual(preview[1]["kind"], "list")
        for fmt in ("html", "preview"):
            self.assertNotIn("私密备注", self.fetch("/api/" + fmt, data)[1].decode())
        status, file = self.fetch("/api/pptx", data)
        self.assertEqual(status, 200)
        slide = Presentation(BytesIO(file)).slides[0]
        self.assertEqual(slide.notes_slide.notes_text_frame.text, "私密备注")
        result = self.fetch("/api/reference?page=2", file)
        self.assertEqual(json.loads(result[1])["page"], 2)

    def test_local_requests_and_validation(self):
        self.assertEqual(self.fetch("/api/start", Origin="https://example.org")[0], 403)
        self.assertEqual(self.fetch("/private")[0], 404)
        self.assertEqual(self.fetch("/api/reference", b"bad")[0], 400)
        self.assertEqual(self.fetch("/api/preview", {"source": "Oops"})[0], 400)
        self.assertEqual(
            self.fetch("/api/preview", {"source": "# Test", "theme": {"ink": "#FAF7EF"}})[0], 400
        )
