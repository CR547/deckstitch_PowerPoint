"""Command-line entry point."""

import argparse
from pathlib import Path

from . import __version__
from .outline import parse


def main():
    parser = argparse.ArgumentParser(prog="deckstitch", description="页序 · 从大纲制作演示文稿")
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("outline", help="列出页型和标题")
    check.add_argument("source", type=Path)
    args = parser.parse_args()
    try:
        for number, slide in enumerate(parse(args.source.read_text("utf-8-sig")), 1):
            print(f"{number:02}  {slide.kind:6}  {slide.title}")
    except (ValueError, OSError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
