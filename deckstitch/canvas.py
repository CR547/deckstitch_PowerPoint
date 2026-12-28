"""A slide in 1280 × 720 design units. Both exporters consume these same objects."""

import re
from dataclasses import dataclass, field
from unicodedata import combining, east_asian_width

from .photos import Photo

WIDTH, HEIGHT = 1280, 720


def estimate(text: str, bold: bool = False) -> float:
    """Conservative em widths, independent of the host font installation."""
    total = 0.0
    for ch in text:
        if combining(ch):
            continue
        if east_asian_width(ch) in ("W", "F"):
            total += 1
        elif ch in ".,:;!'| ilI":
            total += 0.34
        elif ch in "mwMW%&@":
            total += 0.97
        elif ch.isupper():
            total += 0.77
        else:
            total += 0.62
    return total * (1.045 if bold else 1.02)


def wrap(text, limit, bold=False):
    lines = []
    for paragraph in text.split("\n"):
        line = ""
        for word in re.findall(r"[a-zA-Z0-9][-a-zA-Z0-9_./]*|.", paragraph):
            if line and estimate(line + word, bold) > limit:
                tail = ""
                if word in "，。！？、；：）】》”’…" and len(line) > 1:
                    line, tail = line[:-1], line[-1:]
                lines.append(line.rstrip())
                line = tail
            if estimate(word, bold) > limit:
                for char in word:
                    if line and estimate(line + char, bold) > limit:
                        lines.append(line)
                        line = ""
                    line += char
            elif line or not word.isspace():
                line += word
        if line:
            lines.append(line.rstrip())
    return lines


@dataclass(frozen=True)
class Text:
    name: str
    x: int
    y: float
    width: int
    lines: tuple[str, ...]
    size: int
    color: str
    bold: bool = False

    @property
    def leading(self):
        return round(self.size * 1.36)


@dataclass(frozen=True)
class Shape:
    kind: str
    color: str
    points: tuple


@dataclass(frozen=True)
class Picture:
    photo: Photo
    alt: str
    frame: tuple[int, int, int, int]


@dataclass
class Canvas:
    background: str
    font: str
    title: str
    notes: str
    elements: list[Text | Shape | Picture] = field(default_factory=list)

    def box(self, x, y, w, h, color, *, oval=False):
        self.elements.append(Shape("ellipse" if oval else "rect", color, (x, y, w, h)))

    def polygon(self, points, color):
        self.elements.append(Shape("polygon", color, tuple(points)))

    def picture(self, photo, alt, x, y, width, height):
        factor = min(width / photo.width, height / photo.height)
        w, h = max(1, round(photo.width * factor)), max(1, round(photo.height * factor))
        self.elements.append(
            Picture(photo, alt, (x + (width - w) // 2, y + (height - h) // 2, w, h))
        )

    def text(self, name, text, x, y, w, h, size, color, *, bold=False, minimum=18, center=False):
        if not text:
            return
        if len(text) > 3000:
            raise ValueError(f"{name}太长，请精简文字或拆页")
        # Bound the work before wrapping a long pasted paragraph. If its smallest
        # type size cannot fit even the total line width, a larger size cannot help.
        max_lines = h // round(minimum * 1.36)
        if estimate(text.replace("\n", "").replace(" ", ""), bold) * minimum > w * max_lines:
            raise ValueError(f"{name}在当前版式中放不下，请精简文字或拆页")
        for pt in range(size, minimum - 1, -1):
            lines = wrap(text, w / pt, bold)
            height = len(lines) * round(pt * 1.36)
            if height <= h and all(estimate(line, bold) * pt <= w + 0.01 for line in lines):
                top = y + (h - height) / 2 if center else y
                self.elements.append(Text(name, x, top, w, tuple(lines), pt, color, bold))
                return
        raise ValueError(f"{name}在当前版式中放不下，请精简文字或拆页")
