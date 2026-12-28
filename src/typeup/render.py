"""Compatibility imports for the original rendering API."""

from .documents.note import (
    combine_notes,
    dated_notes,
    defaults_file,
    front_matter_meta,
    meta_args,
    render_note,
)
from .documents.report import render_report
from .engine.renderer import MIN_PANDOC, RenderError, default_output, pandoc_version

__all__ = [
    "MIN_PANDOC",
    "RenderError",
    "combine_notes",
    "dated_notes",
    "default_output",
    "defaults_file",
    "front_matter_meta",
    "meta_args",
    "pandoc_version",
    "render_note",
    "render_report",
]
