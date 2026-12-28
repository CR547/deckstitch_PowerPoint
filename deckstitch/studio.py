"""Loopback-only editor. Each request is self-contained and keeps source material in memory."""

import json
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from .layout import compose_all
from .outline import parse, split_pages
from .photos import MAX_INPUT, load_pictures, normalize
from .powerpoint import powerpoint
from .preview import presentation_html, svg
from .reference import LIMIT, inspect_reference
from .theme import STYLES, Theme

ROOT = Path(__file__).resolve().parent
PPTX = "application/vnd.openxmlformats-officedocument.presentationml.presentation"
ASSETS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/studio.css": ("studio.css", "text/css; charset=utf-8"),
    "/studio.js": ("studio.js", "text/javascript; charset=utf-8"),
    "/mark.svg": ("mark.svg", "image/svg+xml"),
}


def editor_pages(source):
    result = []
    for page, raw in zip(parse(source), split_pages(source)):
        body = "\n".join(s for s in raw.splitlines() if not s.strip().startswith("??? "))
        result.append(
            {"source": body.strip(), "notes": page.notes, "comment": "", "checked": False}
        )
    return result


def unpack(project):
    """Convert a saved browser project into the same input consumed by the CLI."""
    if not isinstance(project, dict) or project.get("format") != "deckstitch/1":
        raise ValueError("无法识别这个项目")
    pages = project.get("pages")
    if not isinstance(pages, list) or not 1 <= len(pages) <= 100:
        raise ValueError("需要 1 至 100 页")
    chunks = []
    for page in pages:
        if (
            not isinstance(page, dict)
            or not isinstance(page.get("source"), str)
            or not isinstance(page.get("notes"), str)
        ):
            raise ValueError("页面内容或备注格式无效")
        notes = ["??? " + line for line in page["notes"].splitlines() if line.strip()]
        chunks.append("\n".join([page["source"].strip(), *notes]))
    if len(split_pages("\n\n---\n\n".join(chunks))) != len(pages):
        raise ValueError("项目内单页不能再分页")
    Theme.load(project.get("theme", {}))
    return {
        "source": "\n\n---\n\n".join(chunks),
        "theme": project.get("theme", {}),
        "assets": project.get("assets", {}),
    }


def encode(data):
    return ("application/json; charset=utf-8", json.dumps(data, ensure_ascii=False).encode())


def generate(path, data):
    if not isinstance(data, dict) or not isinstance(data.get("source"), str):
        raise ValueError("需要一份文本大纲")
    if path == "/api/parse":
        return encode(editor_pages(data["source"]))
    slides = parse(data["source"])
    pictures = load_pictures(slides, assets=data.get("assets"))
    pages = compose_all(slides, Theme.load(data.get("theme", {})), pictures)
    if path == "/api/preview":
        return encode(
            [
                {"svg": svg(page), "title": slide.title, "kind": slide.kind}
                for slide, page in zip(slides, pages)
            ]
        )
    if path == "/api/html":
        return "text/html; charset=utf-8", presentation_html(pages)
    if path == "/api/pptx":
        return PPTX, powerpoint(pages)
    raise ValueError("不支持的输出格式")


class StudioHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        # Paths and request data can contain private information.
        pass

    def respond(self, mime, data, status=200):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        if self.command == "GET":
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
                "img-src 'self' blob: data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'",
            )
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def local(self):
        host = f"127.0.0.1:{self.server.server_port}"
        return self.headers.get("Host") == host and self.headers.get("Origin") in (
            None,
            "http://" + host,
        )

    def do_GET(self):
        if not self.local():
            return self.send_error(403)
        path = urlsplit(self.path).path
        if path in ASSETS:
            name, mime = ASSETS[path]
            return self.respond(mime, (ROOT / "web" / name).read_bytes())
        if path == "/api/start":
            sample = (ROOT / "examples/shore.md").read_text("utf-8")
            return self.respond(*encode({"styles": STYLES, "pages": editor_pages(sample)}))
        self.send_error(404)

    def do_POST(self):
        if not self.local() or self.headers.get("X-Deckstitch") != "studio":
            return self.send_error(403)
        url = urlsplit(self.path)
        if url.path not in (
            "/api/reference",
            "/api/photo",
            "/api/preview",
            "/api/parse",
            "/api/html",
            "/api/pptx",
        ):
            return self.send_error(404)
        try:
            limit = MAX_INPUT if url.path == "/api/photo" else LIMIT
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= limit:
                raise ValueError(f"请提交小于等于 {limit // 1024**2} MiB 的非空文件")
            raw = self.rfile.read(length)
            if url.path == "/api/photo":
                result = encode({"uri": normalize(raw).uri()})
            elif url.path == "/api/reference":
                page = int(parse_qs(url.query).get("page", ["1"])[0])
                result = encode(inspect_reference(raw, page))
            else:
                result = generate(url.path, json.loads(raw.decode("utf-8-sig")))
        except (ValueError, OverflowError, RecursionError) as error:
            return self.respond(*encode({"error": str(error)}), status=400)
        self.respond(*result)


def serve(port=0, launch=True):
    if not 0 <= port < 65536:
        raise ValueError("端口范围应在 0 到 65535 之间")
    with ThreadingHTTPServer(("127.0.0.1", port), StudioHandler) as server:
        address = f"http://127.0.0.1:{server.server_port}/"
        print(f"Deckstitch · {address}\n按 Ctrl+C 结束本地编辑。", flush=True)
        if launch:
            webbrowser.open(address)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
