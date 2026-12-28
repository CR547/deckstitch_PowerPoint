"""Start the checkout with its own interpreter, installing runtime dependencies if missing."""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENV = ROOT / ".venv"
PYTHON = ENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def run(*args, check=True):
    return subprocess.run(args, cwd=ROOT, env={**os.environ, "PYTHONUTF8": "1"}, check=check)


def main():
    if not PYTHON.is_file():
        if sys.version_info < (3, 10):
            raise SystemExit("Deckstitch requires Python 3.10 or later.")
        run(sys.executable, "-m", "venv", str(ENV))
    check = run(
        str(PYTHON),
        "-c",
        "import importlib.util as u,sys; sys.exit(int(not all(u.find_spec(n) for n in ('pptx','PIL','lxml','pypdfium2'))))",
        check=False,
    )
    if check.returncode:
        if run(str(PYTHON), "-c", "import pip", check=False).returncode:
            run(str(PYTHON), "-m", "ensurepip")
        run(str(PYTHON), "-m", "pip", "install", "--disable-pip-version-check", ".")
    return run(str(PYTHON), "-m", "deckstitch", *sys.argv[1:], check=False).returncode


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        pass
    except (subprocess.CalledProcessError, OSError) as error:
        raise SystemExit(str(error)) from error
