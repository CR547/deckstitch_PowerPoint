"""Command-line entry point."""

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from . import __version__
from .layout import compose_all
from .outline import parse
from .theme import STYLES, Theme


def bundled_workflow(arguments):
    root = (Path(__file__).resolve().parent / "skills" / "ref-to-pptx").resolve()
    if not arguments:
        raise ValueError(
            "请在 workflow 后指定上游脚本和参数，例如 "
            "python start.py workflow scripts/setup.py --check"
        )
    command = list(arguments)
    prefix = Path(command[0]).name.casefold().removesuffix(".exe")
    if prefix in ("python", "python3", "py"):
        command.pop(0)
        if command and command[0].casefold() in ("-3", "python", "python3"):
            command.pop(0)
    elif prefix in ("node", "nodejs"):
        command.pop(0)
    if not command or command[0].startswith("-"):
        raise ValueError("第一项必须是随附上游 skill 的脚本路径")
    script = (root / command[0]).resolve()
    if not script.is_relative_to(root) or not script.is_file() or script.parent.name != "scripts":
        raise ValueError("请指定 ref-to-pptx scripts/ 或 font-index scripts/ 内的脚本")
    if script.suffix.lower() == ".py":
        bundled_python = (
            root / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        )
        executable = str(bundled_python if bundled_python.is_file() else sys.executable)
    elif script.suffix.lower() in (".cjs", ".mjs", ".js"):
        executable = shutil.which("node")
        if not executable:
            raise ValueError("运行完整工作流需要 Node.js 20 及以上版本")
    else:
        raise ValueError("上游工作流只运行 .py、.js、.cjs 和 .mjs 脚本")
    environment = {**os.environ, "PYTHONUTF8": "1"}
    bundled_master = root / "vendor" / "ppt-master"
    if (bundled_master / "scripts/attribution_guard.py").is_file():
        environment.setdefault("PPT_MASTER_SKILL_DIR", str(bundled_master))
    return subprocess.run(
        [executable, str(script), *command[1:]],
        cwd=root,
        env=environment,
        check=False,
    ).returncode


def write_new(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as destination:
        destination.write(content)


def main():
    parser = argparse.ArgumentParser(prog="deckstitch", description="页序 · 从大纲制作演示文稿")
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command")
    workflow = commands.add_parser("workflow", help="运行完整 ref-to-pptx 工作流脚本")
    workflow.add_argument(
        "arguments", nargs=argparse.REMAINDER, help="上游 scripts/ 路径及原始参数"
    )
    studio = commands.add_parser("studio", help="打开本地编辑器")
    studio.add_argument("--port", type=int, default=0, help="本地端口，默认自动选择")
    studio.add_argument("--no-browser", action="store_true", help="仅显示地址，不自动打开浏览器")
    check = commands.add_parser("outline", help="列出页型和标题")
    check.add_argument("source", type=Path)
    render = commands.add_parser("render", help="将大纲导出为可编辑的幻灯片")
    render.add_argument("source", type=Path)
    render.add_argument("-o", "--output", required=True, type=Path)
    render.add_argument("--style", choices=STYLES)
    render.add_argument("--reference", type=Path, help="取色参考图、PDF 或 PPTX")
    render.add_argument("--page", type=int, default=1, help="参考页码，从 1 开始")
    inspect = commands.add_parser("inspect", help="读取参考稿的配色与字体")
    inspect.add_argument("reference", type=Path)
    inspect.add_argument("--page", type=int, default=1)
    for command, help_text in (
        ("map", "读取模板中的可替换文本"),
        ("fill", "将文字清单写入模板副本"),
    ):
        sub = commands.add_parser(command, help=help_text)
        sub.add_argument("source", type=Path)
        if command == "fill":
            sub.add_argument("changes", type=Path)
        sub.add_argument("-o", "--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        if args.command == "workflow":
            return bundled_workflow(args.arguments)
        if args.command in (None, "studio"):
            from .studio import serve

            return serve(getattr(args, "port", 0), not getattr(args, "no_browser", False))
        if args.command in ("map", "fill"):
            from .reference import LIMIT
            from .template import describe, fill

            with args.source.open("rb") as stream:
                raw = stream.read(LIMIT + 1)
            if args.command == "map":
                table = describe(raw)
                data = json.dumps(table, ensure_ascii=False, indent=2).encode()
                extension = ".json"
            else:
                data = fill(raw, json.loads(args.changes.read_text("utf-8-sig")))
                extension = ".pptx"
            if args.output.suffix.lower() != extension:
                raise ValueError(f"输出文件请使用 {extension} 扩展名")
            write_new(args.output, data)
            print(args.output)
            return
        if getattr(args, "reference", None):
            from .reference import LIMIT, inspect_reference

            with args.reference.open("rb") as file:
                sample = inspect_reference(file.read(LIMIT + 1), args.page)
            if args.command == "inspect":
                print(json.dumps(sample, ensure_ascii=False, indent=2))
                return
        text = args.source.read_text("utf-8-sig")
        project = None
        if args.source.suffix.lower() == ".json":
            from .studio import unpack

            project = unpack(json.loads(text))
            text = project["source"]
        slides = parse(text)
        if args.command == "outline":
            for number, slide in enumerate(slides, 1):
                print(f"{number:02}  {slide.kind:6}  {slide.title}")
            return
        from .powerpoint import powerpoint

        if args.output.suffix.lower() not in (".html", ".pptx"):
            raise ValueError("输出文件需要 .html 或 .pptx 扩展名")
        from .photos import load_pictures

        if project:
            pictures = load_pictures(slides, assets=project["assets"])
        else:
            pictures = load_pictures(slides, folder=args.source.parent)
        style = dict(
            project["theme"] if project and not args.style else STYLES[args.style or "蓝图"]
        )
        if args.reference:
            style.update({k: sample["theme"][k] for k in ("ink", "paper", "accent", "sea")})
        from .preview import presentation_html

        writer = presentation_html if args.output.suffix.lower() == ".html" else powerpoint
        data = writer(compose_all(slides, Theme.load(style), pictures))
        write_new(args.output, data)
        print(f"{len(slides)} 页 · {args.output}")
    except FileExistsError as error:
        parser.exit(1, f"文件已存在，请指定新的输出文件名 · {error.filename}\n")
    except (ValueError, OSError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
