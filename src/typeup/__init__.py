"""Render Markdown notes and reports with bundled layouts."""

from importlib.resources import files
from pathlib import Path

__version__ = "0.1.0"

PACKAGE_DIR = Path(str(files("typeup")))
DATA_DIR = PACKAGE_DIR / "data"
TEMPLATES_DIR = PACKAGE_DIR / "templates"
COMPONENTS = DATA_DIR / "components"
FILTER = COMPONENTS / "academic/marks.lua"
COMBINE_FILTER = COMPONENTS / "academic/combine.lua"
HEADER = COMPONENTS / "academic/notes-header.tex"
MPLSTYLE = PACKAGE_DIR / "notes.mplstyle"

__all__ = [
    "COMBINE_FILTER",
    "DATA_DIR",
    "FILTER",
    "HEADER",
    "MPLSTYLE",
    "PACKAGE_DIR",
    "TEMPLATES_DIR",
    "__version__",
]
