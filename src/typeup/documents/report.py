"""Reports use only their own front matter and assets."""

from pathlib import Path

from ..engine.renderer import RenderError, RenderSpec, default_output
from ..engine.resolver import resolve


def render_report(source: Path, out: Path | None = None, *, layout: str | None = None) -> Path:
    """Render a standalone report without note metadata, marks or file rewriting."""
    selected = resolve(layout, "report")
    if not source.is_file():
        raise RenderError(f"no such report: {source}")
    return RenderSpec(
        layout=selected,
        source=source,
        out=out or default_output(source),
        resources=source.parent,
        options=("--fail-if-warnings",),
    ).render()
