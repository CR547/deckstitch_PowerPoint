"""Static slide previews and a self-contained keyboard-controlled presentation."""

from html import escape
from pathlib import Path
from string import Template

from .canvas import HEIGHT, WIDTH, Picture, Text


def svg(page):
    markup = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" '
        f'role="img" aria-label="{escape(page.title)}" '
        f'font-family="{escape(page.font)}, PingFang SC, Noto Sans CJK SC, sans-serif">',
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="{page.background}"/>',
    ]
    for item in page.elements:
        if isinstance(item, Text):
            weight = 700 if item.bold else 400
            for index, line in enumerate(item.lines):
                baseline = item.y + (index + 0.5) * item.leading + item.size * 0.36
                markup.append(
                    f'<text x="{item.x}" y="{baseline:.2f}" font-size="{item.size}" '
                    f'font-weight="{weight}" xml:space="preserve" fill="{item.color}">{escape(line)}</text>'
                )
        elif isinstance(item, Picture):
            x, y, w, h = item.frame
            markup.append(
                f'<image x="{x}" y="{y}" width="{w}" height="{h}" aria-label="{escape(item.alt)}" href="{item.photo.uri()}"/>'
            )
        elif item.kind == "polygon":
            coords = " ".join(f"{x},{y}" for x, y in item.points)
            markup.append(f'<polygon points="{coords}" fill="{item.color}"/>')
        else:
            x, y, w, h = item.points
            if item.kind == "ellipse":
                markup.append(
                    f'<ellipse cx="{x + w / 2}" cy="{y + h / 2}" rx="{w / 2}" ry="{h / 2}" fill="{item.color}"/>'
                )
            else:
                markup.append(
                    f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{item.color}"/>'
                )
    return "".join(markup) + "</svg>"


def presentation_html(pages):
    template = Template(Path(__file__).with_name("web").joinpath("player.html").read_text("utf-8"))
    slides = "\n".join(
        f'<section data-page="{i}">{svg(page)}</section>' for i, page in enumerate(pages, 1)
    )
    # Speaker notes are intentionally never interpolated into the audience copy.
    return template.substitute(title=escape(pages[0].title), slides=slides).encode("utf-8")
