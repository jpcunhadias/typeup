"""Select a layout independently of argument parsing and note configuration."""

from .manifest import Layout
from .registry import registry

ALIASES = {"classic": "academic/classic", "d": "academic/margin"}
DEFAULTS = {"note": "academic/classic", "report": "reports/analytical"}


class LayoutError(ValueError):
    """The requested layout is unavailable or incompatible."""


def resolve(layout: str | None = None, document: str | None = None) -> Layout:
    if document is not None and document not in DEFAULTS:
        raise LayoutError(f"unknown document type: {document}")
    key = DEFAULTS[document or "note"] if layout is None else ALIASES.get(layout, layout)
    selected = registry().get(key)
    if selected is None:
        raise LayoutError(f"unknown layout {key!r}. Run 'typeup layouts' for available IDs")
    if document is not None and selected.document != document:
        raise LayoutError(f"{key} requires --document {selected.document}, got {document}")
    return selected
