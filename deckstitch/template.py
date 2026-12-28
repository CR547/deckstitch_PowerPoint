"""Change selected PowerPoint text runs while retaining the source slide structure."""

import hashlib
import re
from io import BytesIO
from zipfile import BadZipFile, ZipFile

from lxml import etree as ET
from pptx import Presentation
from pptx.oxml.ns import qn

from .reference import LIMIT, check_archive

FORMAT = "deckstitch/run-map/1"


def _xml(data):
    return ET.fromstring(data, parser=ET.XMLParser(resolve_entities=False, no_network=True))


def _texts(root):
    """Skip dynamic fields, masters, diagram data, notes, and formatting-only runs."""
    result = []
    for run in root.iter(qn("a:r")):
        text = run.find(qn("a:t"))
        if text is None or not (text.text or "").strip():
            continue
        ancestors = {item.tag for item in run.iterancestors()}
        if qn("p:txBody") in ancestors or qn("a:tc") in ancestors:
            result.append(text)
    return result


def _parts(data):
    if len(data) > LIMIT:
        raise ValueError("模板不能超过 32 MiB")
    try:
        check_archive(data)
        with ZipFile(BytesIO(data)) as archive:
            if any(
                p.startswith("_xmlsignatures/") or p.endswith("vbaProject.bin")
                for p in archive.namelist()
            ):
                raise ValueError("请使用未签名、无宏的 PPTX 副本")
        # Presentation order can be different from slide part numbering.
        # Accessing Presentation.slides renumbers parts in memory. Resolve the original
        # relationships instead, because the package is copied from the source bytes.
        deck = Presentation(BytesIO(data))
        order = deck.element.find(qn("p:sldIdLst"))
        if order is None:
            raise ValueError("模板中没有幻灯片")
        return [
            str(deck.part.related_part(ref.get(qn("r:id"))).partname).lstrip("/")
            for ref in order.findall(qn("p:sldId"))
        ]
    except (KeyError, OSError, AttributeError, BadZipFile, ET.XMLSyntaxError) as err:
        raise ValueError("无法读取模板，请检查 PPTX 文件") from err


def describe(data):
    entries = []
    paths = _parts(data)
    with ZipFile(BytesIO(data)) as archive:
        for page, path in enumerate(paths, 1):
            for index, text in enumerate(_texts(_xml(archive.read(path))), 1):
                entries.append(
                    {"page": page, "run": index, "original": text.text, "replacement": text.text}
                )
    return {"format": FORMAT, "sha256": hashlib.sha256(data).hexdigest(), "entries": entries}


def fill(data, changes):
    if not isinstance(changes, dict) or changes.get("format") != FORMAT:
        raise ValueError("请使用 map 命令生成的文字清单")
    if changes.get("sha256") != hashlib.sha256(data).hexdigest():
        raise ValueError("模板与文字清单不匹配，请针对当前文件重新运行 map")
    if not isinstance(changes.get("entries"), list):
        raise ValueError("文字清单缺少 entries 数组")
    paths = _parts(data)
    output = BytesIO()
    with ZipFile(BytesIO(data)) as source:
        touched = {}
        seen = set()
        changed_paths = set()
        for entry in changes["entries"]:
            if not isinstance(entry, dict):
                raise ValueError("文字清单中存在无效记录")
            page, run = entry.get("page"), entry.get("run")
            if type(page) is not int or type(run) is not int or not (1 <= page <= len(paths)):
                raise ValueError("文字清单页码或文本编号无效")
            if (page, run) in seen:
                raise ValueError(f"第 {page} 页第 {run} 段重复")
            seen.add((page, run))
            path = paths[page - 1]
            if path not in touched:
                root = _xml(source.read(path))
                touched[path] = (root, _texts(root))
            texts = touched[path][1]
            if not 1 <= run <= len(texts) or texts[run - 1].text != entry.get("original"):
                raise ValueError(f"第 {page} 页第 {run} 段原文不匹配")
            value = entry.get("replacement")
            if not isinstance(value, str) or re.search(r"[\x00-\x1f]", value):
                raise ValueError(f"第 {page} 页第 {run} 段需要单行文本")
            if value != entry["original"]:
                texts[run - 1].text = value
                changed_paths.add(path)
        if not changed_paths:
            raise ValueError("没有改动，请先编辑 replacement 字段")
        with ZipFile(output, "w") as dest:
            dest.comment = source.comment
            for part in source.infolist():
                if part.filename in changed_paths:
                    content = ET.tostring(
                        touched[part.filename][0],
                        encoding="UTF-8",
                        xml_declaration=True,
                        standalone=True,
                    )
                else:
                    content = source.read(part)
                dest.writestr(part, content)
    return output.getvalue()
