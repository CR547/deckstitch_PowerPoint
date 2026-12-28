"""Read one selected reference page locally. Only style information leaves this module."""

import re
from collections import Counter
from dataclasses import asdict
from io import BytesIO
from math import dist, isfinite
from threading import Lock
from zipfile import BadZipFile, ZipFile

from PIL import Image, ImageOps
from pptx import Presentation
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.oxml import parse_xml
from pptx.oxml.ns import qn

from .theme import Theme, channels, contrast, hex_color, mix, readable_on

LIMIT = 32 * 1024 * 1024
PDF_LOCK = Lock()


def at_page(number, total):
    if not 1 <= number <= total:
        raise ValueError(f"参考稿共 {total} 页，请重新指定页码")
    return number - 1


def sample(image):
    image.thumbnail((384, 384))
    rgba = image.convert("RGBA")
    flat = Image.new("RGB", image.size, "white")
    flat.paste(rgba, mask=rgba.getchannel("A"))
    # A fixed RGB grid protects small highlights from being averaged into a large,
    # unrelated background when a presentation contains only a few flat colours.
    buckets = {}
    for count, (r, g, b) in flat.getcolors(flat.width * flat.height):
        key = (r // 16, g // 16, b // 16)
        cell = buckets.setdefault(key, [0, 0, 0, 0])
        cell[0] += count
        cell[1] += r * count
        cell[2] += g * count
        cell[3] += b * count
    counts = Counter()
    for n, red, green, blue in sorted(buckets.values(), reverse=True)[:32]:
        if not counts or n >= flat.width * flat.height * 0.002:
            counts[hex_color((red / n, green / n, blue / n))] += n
    x, y = flat.width - 1, flat.height - 1
    corners = Counter(hex_color(flat.getpixel(point)) for point in ((0, 0), (x, 0), (0, y), (x, y)))
    corner, votes = corners.most_common(1)[0]
    paper = corner if votes >= 3 else counts.most_common(1)[0][0]
    if paper not in counts:
        counts[paper] = 1
    return counts, paper


def picture(data):
    with Image.open(BytesIO(data), formats=("PNG", "JPEG", "WEBP")) as image:
        if image.width * image.height > 36_000_000:
            raise ValueError("图片过大，请缩小到 3600 万像素以内")
        return sample(ImageOps.exif_transpose(image))


def pdf(data, number):
    import pypdfium2 as pdfium

    with PDF_LOCK, pdfium.PdfDocument(data) as document:
        total = len(document)
        page = document[at_page(number, total)]
        size = max(page.get_size())
        if size <= 0 or not isfinite(size):
            raise ValueError("PDF 页面尺寸无效")
        bitmap = page.render(scale=640 / size)
        try:
            colors, background = sample(bitmap.to_pil().copy())
        finally:
            bitmap.close()
            page.close()
        return colors, background, total


def direct_color(node):
    color = node.get("val") if node.tag == qn("a:srgbClr") else node.get("lastClr")
    if color and re.fullmatch(r"[0-9a-fA-F]{6}", color):
        return "#" + color.upper()
    return None


def check_archive(data):
    with ZipFile(BytesIO(data)) as archive:
        if (
            len(archive.filelist) > 4000
            or sum(f.file_size for f in archive.filelist) > 128 * 1024**2
        ):
            raise ValueError("演示文稿展开后过大，请单独保存所需页面")


def presentation(data, number):
    check_archive(data)
    deck = Presentation(BytesIO(data))
    total = len(deck.slides)
    slide = deck.slides[at_page(number, total)]
    master = slide.slide_layout.slide_master
    scheme = {}
    try:
        theme = parse_xml(master.part.part_related_by(RT.THEME).blob)
        for slot in theme.find(".//" + qn("a:clrScheme")):
            if len(slot) and (color := direct_color(slot[0])):
                scheme[slot.tag.split("}")[-1]] = color
    except (KeyError, TypeError):
        pass
    mapping = master.element.find(qn("p:clrMap"))
    aliases = dict(mapping.attrib) if mapping is not None else {}

    def resolve(node):
        if node.tag == qn("a:schemeClr"):
            name = node.get("val")
            return scheme.get(aliases.get(name, name))
        return direct_color(node)

    paper = scheme.get(aliases.get("bg1", "lt1"), "#FFFFFF")
    for source in (master, slide.slide_layout, slide):
        back = source.element.find(".//" + qn("p:bg"))
        if back is not None:
            paper = next((color for el in back.iter() if (color := resolve(el))), paper)
    colors = Counter()
    fonts = Counter()
    for node in slide.element.iter():
        if node.tag in (qn("a:solidFill"), qn("a:gs")) and len(node):
            if color := resolve(node[0]):
                colors[color] += 1
        if node.tag in (qn("a:latin"), qn("a:ea")):
            face = node.get("typeface", "")
            if re.fullmatch(r"[\w .\-]{1,64}", face) and face.strip():
                fonts[face] += 1
    # Only inspect pictures actually displayed on the selected slide.
    for image in list(slide.element.iter(qn("a:blip")))[:3]:
        ref = image.get(qn("r:embed"))
        if not ref:
            continue
        try:
            swatches, base = picture(slide.part.related_part(ref).blob)
        except (OSError, ValueError, KeyError, Image.DecompressionBombError):
            continue
        if not colors:
            paper = base
        colors.update(key for key, _ in swatches.most_common(5))
    if len(colors) < 3:
        colors.update(c for k, c in scheme.items() if k in ("dk1", "accent1", "accent2"))
    colors[paper] += 1
    return colors, paper, total, [face for face, _ in fonts.most_common(6)]


def derive(colors, paper):
    """Choose usable text and two separated highlights, preserving the source background."""
    palette = []
    for color, _ in colors.most_common():
        if all(dist(channels(color), channels(prior)) > 28 for prior in palette):
            palette.append(color)

    readable = [c for c in palette if contrast(c, paper) >= 4.5]
    ink = max(readable, key=lambda c: contrast(c, paper), default=readable_on(paper))

    def chroma(color):
        rgb = channels(color)
        return max(rgb) - min(rgb)

    picks = [c for c in palette if contrast(c, paper) >= 1.6 and c != ink]
    accent = max(picks, key=chroma, default=mix(ink, paper, 0.2))
    others = [c for c in picks if c != accent]
    sea = max(
        others, key=lambda c: dist(channels(c), channels(accent)), default=mix(ink, paper, 0.42)
    )
    theme = Theme(paper=paper, ink=ink, accent=accent, sea=sea)
    return asdict(theme), palette[:8]


def inspect_reference(data: bytes, number=1) -> dict:
    if len(data) > LIMIT:
        raise ValueError("参考文件不能超过 32 MiB")
    fonts = []
    try:
        if data.startswith(b"PK"):
            kind = "PPTX"
            colors, paper, total, fonts = presentation(data, number)
        elif data.startswith(b"%PDF-"):
            kind = "PDF"
            colors, paper, total = pdf(data, number)
        else:
            kind, total = "图片", 1
            at_page(number, total)
            colors, paper = picture(data)
    except (
        OSError,
        RuntimeError,
        BadZipFile,
        KeyError,
        IndexError,
        AttributeError,
        TypeError,
        Image.DecompressionBombError,
        SyntaxError,
    ) as exc:
        raise ValueError("无法读取参考稿，请使用未加密的 PPTX、PDF、PNG、JPEG 或 WebP") from exc
    theme, palette = derive(colors, paper)
    return {
        "kind": kind,
        "page": number,
        "total": total,
        "theme": theme,
        "colors": palette,
        "fonts": fonts,
    }
