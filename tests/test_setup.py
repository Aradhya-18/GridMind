from pathlib import Path
import subprocess
import sys

import gridmind

ROOT = Path(__file__).resolve().parents[1]


def test_local_package():
    assert Path(gridmind.__file__).resolve().parent == ROOT / "src/gridmind"


def test_environment():
    subprocess.run([sys.executable, ROOT / "scripts/check_environment.py"], check=True)


def test_setup_documents():
    for name in ("README.md", "AGENTS.md", ".gitignore", "requirements.txt",
                 "docs/research_log.md"):
        assert (ROOT / name).stat().st_size > 0
