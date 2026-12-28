"""Build Deckstitch with the exact upstream skill files recorded in its lock."""

import json
from pathlib import Path

from setuptools import setup

ROOT = Path(__file__).resolve().parent
LOCK = ROOT / "deckstitch" / "skill-lock.json"
lock = json.loads(LOCK.read_text(encoding="utf-8"))
skill_files = [f"skills/ref-to-pptx/{path}" for path in lock["files"]]

setup(
    package_data={
        "deckstitch": ["web/*", "examples/*.md", "skill-lock.json", *skill_files],
    },
)
