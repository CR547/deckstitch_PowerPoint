"""Shared design tokens for the two export formats."""

import re
from dataclasses import asdict, dataclass, fields


def channels(color: str) -> tuple[int, int, int]:
    if not isinstance(color, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
        raise ValueError("请使用六位十六进制颜色，例如 #126561")
    return tuple(bytes.fromhex(color[1:]))


def hex_color(rgb) -> str:
    return "#" + bytes(round(v) for v in rgb).hex().upper()


def mix(a: str, b: str, weight: float) -> str:
    return hex_color(x * (1 - weight) + y * weight for x, y in zip(channels(a), channels(b)))


def luminance(color: str) -> float:
    def linear(v):
        x = v / 255
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4

    return sum(linear(v) * w for v, w in zip(channels(color), (0.2126, 0.7152, 0.0722)))


def contrast(a: str, b: str) -> float:
    low, high = sorted((luminance(a), luminance(b)))
    return (high + 0.05) / (low + 0.05)


def readable_on(background: str) -> str:
    return max(("#101820", "#FFFFFF"), key=lambda c: contrast(background, c))


@dataclass(frozen=True)
class Theme:
    paper: str = "#FAF7EF"
    ink: str = "#102F38"
    accent: str = "#F56037"
    sea: str = "#087A80"
    font: str = "Microsoft YaHei"
    motif: str = "fold"

    def __post_init__(self):
        for color in (self.paper, self.ink, self.accent, self.sea):
            channels(color)
        if contrast(self.paper, self.ink) < 4.5:
            raise ValueError("文字和纸张的对比度过低，请调整其中一种颜色")
        if self.motif not in ("coast", "fold", "plain"):
            raise ValueError("不支持这个图形样式")
        if (
            not isinstance(self.font, str)
            or not re.fullmatch(r"[\w .\-]{1,64}", self.font)
            or not self.font.strip()
        ):
            raise ValueError("请使用单个本地字体名称")

    @classmethod
    def load(cls, options):
        if not isinstance(options, dict) or options.keys() - {f.name for f in fields(cls)}:
            raise ValueError("样式字段无效")
        return cls(**options)


STYLES = {
    "海岸": asdict(Theme(motif="coast")),
    "蓝图": asdict(Theme("#F2F4FC", "#101B42", "#FFAA37", "#315BE0")),
    "苔原": asdict(Theme("#F5F2E6", "#1B382E", "#D67940", "#498967")),
    "夜航": asdict(Theme("#112133", "#F5F0DF", "#FFD36E", "#398C9C", motif="coast")),
}
