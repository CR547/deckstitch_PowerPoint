"""Command-line entry point."""

import argparse
from pathlib import Path

from . import __version__
from .layout import compose_all
from .outline import parse
from .theme import STYLES, Theme


def main():
    parser = argparse.ArgumentParser(prog="deckstitch", description="页序 · 从大纲制作演示文稿")
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("outline", help="列出页型和标题")
    check.add_argument("source", type=Path)
    render = commands.add_parser("render", help="将大纲导出为可编辑的幻灯片")
    render.add_argument("source", type=Path)
    render.add_argument("-o", "--output", required=True, type=Path)
    render.add_argument("--style", choices=STYLES, default="蓝图")
    args = parser.parse_args()
    try:
        slides = parse(args.source.read_text("utf-8-sig"))
        if args.command == "outline":
            for number, slide in enumerate(slides, 1):
                print(f"{number:02}  {slide.kind:6}  {slide.title}")
            return
        from .powerpoint import powerpoint

        if args.output.suffix.lower() != ".pptx":
            raise ValueError("输出文件需要 .pptx 扩展名")
        data = powerpoint(compose_all(slides, Theme.load(STYLES[args.style])))
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("xb") as destination:
            destination.write(data)
        print(f"{len(slides)} 页 · {args.output}")
    except (ValueError, OSError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
