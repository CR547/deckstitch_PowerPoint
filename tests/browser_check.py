"""Run against an installed Chromium browser. No persistent data is written."""

import argparse
import json
import threading
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image
from playwright.sync_api import expect, sync_playwright
from pptx import Presentation

from deckstitch.studio import StudioHandler, ThreadingHTTPServer


def exercise(page, folder):
    def select(name):
        return page.locator("#" + name)

    def download(menu, option):
        select(menu).click()
        with page.expect_download() as task:
            select(option).click()
        file = folder / task.value.suggested_filename
        task.value.save_as(file)
        return file

    expect(select("canvas").locator("svg")).to_be_visible()
    expect(page.locator(".thumb")).to_have_count(5)
    for width, height in ((320, 740), (390, 844), (1024, 768), (1440, 900)):
        page.set_viewport_size({"width": width, "height": height})
        assert page.evaluate("document.body.scrollWidth <= innerWidth")
        box = select("canvas").bounding_box()
        assert abs(box["width"] / box["height"] - 16 / 9) < 0.02
    select("toggle").click()
    page.locator("#grid button").nth(1).click()
    expect(select("position")).to_have_text("02 / 05")
    select("duplicate").click()
    expect(page.locator(".thumb")).to_have_count(6)
    select("source").fill("## 直接编辑\n- 春天 | 20%\n- 夏天 | 80%")
    expect(select("kind")).to_have_text("条形图")
    select("notes").fill("讲者的草稿")
    page.locator('[data-tab="review"]').click()
    select("comment").fill("内部审阅记录")
    select("checked").check()
    expect(select("progressText")).to_have_text("1 / 6")
    page.locator('[data-tab="style"]').click()
    page.locator('[data-preset="蓝图"]').click()
    expect(select("checked")).not_to_be_checked()
    expect(select("themeName")).to_have_text("蓝图")
    select("undo").click()
    expect(select("themeName")).to_have_text("海岸")
    expect(select("checked")).to_be_checked()
    select("redo").click()
    select("remove").click()
    expect(page.locator(".thumb")).to_have_count(5)
    select("undo").click()
    expect(select("canvas")).to_contain_text("直接编辑")
    page.locator(".thumb").nth(2).drag_to(page.locator(".thumb").nth(1))
    expect(select("position")).to_have_text("02 / 06")
    expect(select("canvas")).to_contain_text("直接编辑")
    select("play").click()
    page.keyboard.press("ArrowRight")
    expect(select("playPosition")).to_have_text("03 / 06")
    page.keyboard.press("Escape")
    expect(select("theater")).not_to_be_visible()
    pptx = download("export", "pptx")
    deck = Presentation(BytesIO(pptx.read_bytes()))
    assert len(deck.slides) == 6
    assert "直接编辑" in [s.text for s in deck.slides[1].shapes if s.has_text_frame]
    assert deck.slides[1].notes_slide.notes_text_frame.text == "讲者的草稿"
    assert all("内部审阅记录" not in s.text for s in deck.slides[1].shapes if s.has_text_frame)
    html = download("export", "html").read_text("utf-8")
    assert "内部审阅记录" not in html and "讲者的草稿" not in html
    assert "内部审阅记录" in download("export", "report").read_text("utf-8")
    saved = download("file", "save")
    assert json.loads(saved.read_text("utf-8"))["pages"][1]["comment"] == "内部审阅记录"
    select("refInput").set_input_files(pptx)
    expect(select("total")).to_have_text("/ 6")
    select("refPage").fill("3")
    select("sample").click()
    expect(select("message")).to_contain_text("第 3 页")
    select("file").click()
    select("create").click()
    expect(page.locator(".thumb")).to_have_count(1)
    select("openInput").set_input_files(saved)
    expect(page.locator(".thumb")).to_have_count(6)
    select("next").click()
    expect(select("comment")).to_have_value("内部审阅记录")
    select("source").fill("没有标题")
    expect(select("error")).to_be_visible()
    expect(select("export")).to_be_disabled()
    select("undo").click()
    expect(select("export")).to_be_enabled()
    select("add").click()
    expect(page.locator(".thumb")).to_have_count(7)
    page.reload()
    expect(page.locator(".thumb")).to_have_count(7)
    photo = folder / "test.png"
    Image.new("RGB", (400, 300), "#0B6F70").save(photo)
    page.locator('[data-tab="edit"]').click()
    select("photoInput").set_input_files(photo)
    expect(select("canvas").locator("image")).to_have_count(1)
    project = download("file", "save")
    assert len(json.loads(project.read_text("utf-8"))["assets"]) == 1
    select("discardPhoto").click()
    expect(select("canvas").locator("image")).to_have_count(0)
    select("openInput").set_input_files(project)
    expect(select("canvas").locator("image")).to_have_count(1)
    output = download("export", "pptx")
    assert any(shape.name == "配图" for shape in Presentation(str(output)).slides[0].shapes)
    select("discardPhoto").click()
    expect(select("canvas").locator("image")).to_have_count(0)
    without = download("file", "save")
    assert not json.loads(without.read_text("utf-8"))["assets"]


def main(channel):
    with (
        ThreadingHTTPServer(("127.0.0.1", 0), StudioHandler) as server,
        sync_playwright() as pw,
        TemporaryDirectory() as folder,
    ):
        threading.Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(channel=channel)
        try:
            page = browser.new_page()
            page.set_default_timeout(5000)
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            exercise(page, Path(folder))
            assert not errors, errors
            print("Browser checks passed")
        finally:
            browser.close()
            server.shutdown()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--channel", help="e.g. msedge or chrome")
    main(parser.parse_args().channel)
