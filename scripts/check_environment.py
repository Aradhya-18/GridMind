"""Check the project layout and dependency imports from any working directory."""

import importlib
from importlib.metadata import version
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
DIRECTORIES = (
    "data/raw/electricity", "data/raw/weather", "data/raw/forecasts",
    "data/processed", "src/gridmind", "scripts", "models", "reports",
    "notebooks", "tests", "docs",
)
PACKAGES = (
    "pandas", "numpy", "scikit-learn", "scipy", "matplotlib", "requests",
    "holidays", "joblib", "xgboost", "pytest", "streamlit",
)


def main():
    print(f"Python {sys.version.split()[0]} ({sys.executable})")
    failures = []
    if Path(sys.prefix).resolve() != ROOT / ".venv":
        failures.append("Run this check with the project's .venv interpreter.")
    for directory in DIRECTORIES:
        if not (ROOT / directory).is_dir():
            failures.append(f"Missing directory: {directory}")
    sys.path.insert(0, str(ROOT / "src"))
    for name in ("gridmind", *PACKAGES):
        module = "sklearn" if name == "scikit-learn" else name
        try:
            importlib.import_module(module)
            print(name, "(local package)" if name == "gridmind" else version(name))
        except Exception as error:
            failures.append(f"{name}: {error}")
    for failure in failures:
        print(f"FAIL: {failure}", file=sys.stderr)
    if not failures:
        print(f"Verified {len(DIRECTORIES)} directories and all imports.")
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
