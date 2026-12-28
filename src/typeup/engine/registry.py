"""Discover layouts only in the installed package."""

from collections.abc import Mapping
from functools import cache
from pathlib import Path
from types import MappingProxyType

from .. import DATA_DIR
from .manifest import Layout, read_layout


def discover(data: Path) -> dict[str, Layout]:
    data = data.resolve()
    layouts = data / "layouts"
    result = {}
    for path in sorted(layouts.glob("*/*/layout.toml")):
        try:
            if path.resolve() != path:
                raise ValueError("expected a bundled manifest, not a symlink")
            layout = read_layout(path, data / "components")
        except (ValueError, OSError, RuntimeError) as error:
            raise ValueError(f"{path}: {error}") from error
        result[layout.id] = layout
    if not result:
        raise ValueError(f"no bundled layouts found in {layouts}")
    return result


@cache
def registry() -> Mapping[str, Layout]:
    return MappingProxyType(discover(DATA_DIR))
