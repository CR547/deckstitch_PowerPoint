"""The small line-based format shared by the editor and command line."""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Slide:
    title: str
    kind: str
    tag: str = ""
    body: str = ""
    items: tuple[str, ...] = ()
    values: tuple[float, ...] = ()
    notes: str = ""
    image: str = ""
    alt: str = ""


def parse_page(source: str) -> Slide:
    title = tag = image = alt = ""
    cover = False
    body, notes, items, values, quotes = [], [], [], [], []
    for raw in source.strip().splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith(("# ", "## ")):
            if title:
                raise ValueError("每页只放一个标题，换页请单独写一行 ---")
            cover = line.startswith("# ")
            title = line.split(maxsplit=1)[1]
        elif line.startswith("!["):
            match = re.fullmatch(r"!\[([^\]]*)\]\((.+)\)", line)
            if not match or not match[2].strip() or image:
                raise ValueError("每页可配一张图片，单独一行写 ![说明](图片文件名)")
            alt, image = match[1].strip(), match[2].strip()
        elif line.startswith("@ "):
            if tag:
                raise ValueError("每页只能有一条 @ 题签")
            tag = line[2:].strip()
        elif line.startswith("??? "):
            notes.append(line[4:].strip())
        elif line.startswith("> "):
            quotes.append(line[2:].strip())
        elif line.startswith("- "):
            item = line[2:].strip()
            metric = re.fullmatch(r"(.+?)\s*\|\s*([+-]?\d+(?:\.\d+)?)\s*[%％]", item)
            if metric:
                value = float(metric[2])
                if not 0 <= value <= 100:
                    raise ValueError("条形图数据应在 0% 和 100% 之间")
                values.append(value)
                item = metric[1].strip()
            items.append(item)
        else:
            body.append(line)
    if not title:
        raise ValueError("请用 # 或 ## 加空格写一个标题")
    if len(items) > 6:
        raise ValueError("每页最多放 6 项，请拆分到下一页")
    if values and len(values) != len(items):
        raise ValueError("同一页的各项须全部带百分比，或全部使用普通列表")
    if items and quotes:
        raise ValueError("请将列表和引语分为两页")
    if image and (items or quotes):
        raise ValueError("图片可放在封面或纯文字页面，请将图表、列表或引语分到另一页")
    if cover and (items or quotes):
        raise ValueError("封面只放标题和副标题，正文页请用 ## 开头")
    if quotes:
        kind = "quote"
        items = ["\n".join(quotes)]
    elif values:
        kind = "bars"
    elif items:
        kind = "list"
    else:
        kind = "cover" if cover else "text"
    return Slide(
        title, kind, tag, "\n".join(body), tuple(items), tuple(values), "\n".join(notes), image, alt
    )


def split_pages(text: str) -> list[str]:
    text = text.replace("\r\n", "\n").replace("\r", "\n").lstrip("\ufeff")
    if len(text) > 200_000 or re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", text):
        raise ValueError("请使用 20 万字以内的纯文本")
    pages = [part.strip() for part in re.split(r"(?m)^[ \t]*---[ \t]*$", text)]
    if len(pages) > 100:
        raise ValueError("单个文件最多 100 页")
    return pages


def parse(text: str) -> list[Slide]:
    pages = []
    for number, source in enumerate(split_pages(text), 1):
        try:
            pages.append(parse_page(source))
        except ValueError as error:
            raise ValueError(f"第 {number} 页 · {error}") from error
    return pages
