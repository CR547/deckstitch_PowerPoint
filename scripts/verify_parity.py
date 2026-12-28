"""Verify every bundled upstream file and its original workflow fingerprint."""

import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parent.parent / "deckstitch/skills/ref-to-pptx/scripts")
)

from workflow_version import current_version

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "deckstitch/skills/ref-to-pptx"
LOCK = ROOT / "deckstitch/skill-lock.json"
GENERATED = {
    ".git",
    ".venv",
    "node_modules",
    "work",
    "vendor",
    "__pycache__",
    "build",
    "dist",
    ".ruff_cache",
    ".pytest_cache",
}


def verify():
    lock = json.loads(LOCK.read_text(encoding="utf-8"))
    expected_files = lock.get("files", {})
    existing = {
        path.relative_to(SOURCE).as_posix()
        for path in SOURCE.rglob("*")
        if path.is_file()
        and not GENERATED.intersection(path.relative_to(SOURCE).parts)
        and path.suffix not in (".pyc", ".pyo")
    }
    failures = []
    if set(expected_files) != existing:
        failures.append(
            {
                "kind": "tree",
                "missing": sorted(set(expected_files) - existing),
                "added": sorted(existing - set(expected_files)),
            }
        )
    for name, expected in expected_files.items():
        path = SOURCE / name
        if not path.is_file():
            continue
        actual = sha256(path.read_bytes()).hexdigest()
        if actual != expected:
            failures.append(
                {
                    "kind": "file",
                    "path": name,
                    "expected": expected,
                    "actual": actual,
                }
            )
    version = current_version(SOURCE)
    if lock.get("workflow_sha256") != version["sha256"]:
        failures.append(
            {
                "kind": "workflow",
                "expected": lock.get("workflow_sha256"),
                "actual": version["sha256"],
            }
        )
    try:
        actual_tree = subprocess.check_output(
            ["git", "rev-parse", f"HEAD:{SOURCE.relative_to(ROOT).as_posix()}"],
            cwd=ROOT,
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
    except (FileNotFoundError, subprocess.CalledProcessError):
        actual_tree = None
    if actual_tree is not None and lock.get("tree") != actual_tree:
        failures.append(
            {
                "kind": "git-tree",
                "expected": lock.get("tree"),
                "actual": actual_tree,
            }
        )
    result = {
        "status": "failed" if failures else "passed",
        "commit": lock.get("commit"),
        "tree": lock.get("tree"),
        "files": len(expected_files),
        "workflow_sha256": version["sha256"],
        "git_tree_checked": actual_tree is not None,
        "failures": failures,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return bool(failures)


if __name__ == "__main__":
    try:
        raise SystemExit(int(verify()))
    except (OSError, ValueError, KeyError, TypeError) as error:
        sys.exit(f"Parity check failed: {error}")
