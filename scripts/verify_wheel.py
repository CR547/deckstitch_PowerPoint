"""Check that a built wheel contains exactly the locked upstream skill tree."""

import argparse
import json
import sys
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / "deckstitch" / "skill-lock.json"
PREFIX = "deckstitch/skills/ref-to-pptx/"


def verify(wheel):
    lock = json.loads(LOCK.read_text(encoding="utf-8"))
    expected = lock["files"]
    with ZipFile(wheel) as archive:
        entries = {
            name.removeprefix(PREFIX): name
            for name in archive.namelist()
            if name.startswith(PREFIX) and not name.endswith("/")
        }
        missing = sorted(set(expected) - set(entries))
        added = sorted(set(entries) - set(expected))
        changed = sorted(
            path
            for path, digest in expected.items()
            if path in entries and sha256(archive.read(entries[path])).hexdigest() != digest
        )
    result = {
        "status": "passed" if not (missing or added or changed) else "failed",
        "wheel": str(wheel),
        "files": len(expected),
        "missing": missing,
        "added": added,
        "changed": changed,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return bool(missing or added or changed)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheel", type=Path)
    args = parser.parse_args()
    try:
        raise SystemExit(int(verify(args.wheel)))
    except (OSError, ValueError, KeyError, TypeError) as error:
        sys.exit(f"Wheel verification failed: {error}")
