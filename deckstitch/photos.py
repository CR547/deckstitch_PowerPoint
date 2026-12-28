"""Resolve user-selected raster assets without adding external links to a deck."""

import base64
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageOps

MAX_INPUT = 16 * 1024**2
MAX_TOTAL = 24 * 1024**2


@dataclass(frozen=True)
class Photo:
    data: bytes
    mime: str
    width: int
    height: int

    def uri(self):
        return "data:" + self.mime + ";base64," + base64.b64encode(self.data).decode("ascii")


def normalize(raw: bytes) -> Photo:
    if not raw or len(raw) > MAX_INPUT:
        raise ValueError("配图需要小于等于 16 MiB")
    try:
        with Image.open(BytesIO(raw), formats=("PNG", "JPEG", "WEBP")) as source:
            if source.width * source.height > 36_000_000:
                raise ValueError("配图超过 3600 万像素，请先缩小")
            if getattr(source, "is_animated", False):
                raise ValueError("请先将动图转换成一张静态图片")
            picture = ImageOps.exif_transpose(source)
            picture.thumbnail((1920, 1920), Image.Resampling.LANCZOS)
            alpha = "A" in picture.getbands() or "transparency" in picture.info
            picture = picture.convert("RGBA" if alpha else "RGB")
            picture.info.clear()
            target = BytesIO()
            if alpha:
                picture.save(target, "PNG")
            else:
                picture.save(target, "JPEG", quality=93, subsampling=0)
            return Photo(target.getvalue(), "image/png" if alpha else "image/jpeg", *picture.size)
    except (OSError, Image.DecompressionBombError) as exc:
        raise ValueError("配图需要是有效的 PNG、JPEG 或 WebP") from exc


def load_pictures(slides, *, folder: Path | None = None, assets=None):
    """The HTTP editor must explicitly supply every image, never a file-system path."""
    if assets is not None and not isinstance(assets, dict):
        raise ValueError("项目的配图数据无效")
    pictures = {}
    size = 0
    for index, slide in enumerate(slides, 1):
        key = slide.image
        if not key or key in pictures:
            continue
        if folder is not None:
            root = folder.resolve()
            path = (root / key).resolve()
            if not path.is_relative_to(root) or not path.is_file():
                raise ValueError(f"第 {index} 页 · 配图应保存在大纲所在目录或子目录中")
            with path.open("rb") as source:
                raw = source.read(MAX_INPUT + 1)
        else:
            value = (assets or {}).get(key)
            if not isinstance(value, str) or not value.startswith(
                ("data:image/png;base64,", "data:image/jpeg;base64,")
            ):
                raise ValueError(f"第 {index} 页 · 请为 {key} 选择本地配图")
            raw = base64.b64decode(value.split(",", 1)[1], validate=True)
        pic = normalize(raw)
        size += len(pic.data)
        if size > MAX_TOTAL:
            raise ValueError("配图总量过大，请缩小图片或拆分项目")
        pictures[key] = pic
    return pictures
