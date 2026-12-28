"""Read one bundled layout without running Pandoc or executing any assets."""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Layout:
    id: str
    document: str
    name: str
    description: str
    headers: tuple[Path, ...]
    filters: tuple[Path, ...]
    variables: tuple[tuple[str, str], ...]
    use_note_typography: bool


def _assets(value: object, folder: Path, components: Path, suffix: str) -> tuple[Path, ...]:
    if not isinstance(value, list):
        raise ValueError(f"expected a list of {suffix} files")
    assets = []
    for ref in value:
        if not isinstance(ref, str) or not ref.endswith(suffix):
            raise ValueError(f"expected a {suffix} file, got {ref!r}")
        root = components if ref.startswith("@") else folder
        path = Path(ref.removeprefix("@"))
        asset = (root / path).resolve()
        if path.is_absolute() or ".." in path.parts or not asset.is_relative_to(root):
            raise ValueError(f"asset must stay inside {root}: {ref}")
        if not asset.is_file():
            raise ValueError(f"missing asset: {ref}")
        assets.append(asset)
    return tuple(assets)


def read_layout(path: Path, components: Path) -> Layout:
    folder = path.parent
    layout_id = f"{folder.parent.name}/{folder.name}"
    if not re.fullmatch(r"[a-z][a-z0-9-]*/[a-z][a-z0-9-]*", layout_id):
        raise ValueError(f"invalid layout ID: {layout_id}")
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    required = {"schema", "document", "name", "description", "headers"}
    if missing := required - data.keys():
        raise ValueError(f"missing fields: {sorted(missing)}")
    if extra := data.keys() - required - {"filters", "variables", "use_note_typography"}:
        raise ValueError(f"unknown fields: {sorted(extra)}")
    if type(data["schema"]) is not int or data["schema"] != 1:
        raise ValueError("expected schema = 1")
    if data["document"] not in ("note", "report"):
        raise ValueError("document must be note or report")
    for field in ("name", "description"):
        if not isinstance(data[field], str) or not data[field].strip():
            raise ValueError(f"{field} must be a non-empty string")
    typography = data.get("use_note_typography", False)
    if not isinstance(typography, bool) or (typography and data["document"] != "note"):
        raise ValueError("use_note_typography is a boolean option for notes")
    variables = data.get("variables", {})
    if not isinstance(variables, dict) or not all(
        re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", key) and isinstance(value, str)
        for key, value in variables.items()
    ):
        raise ValueError("variables must map Pandoc variable names to strings")
    headers = _assets(data["headers"], folder, components, ".tex")
    if not headers:
        raise ValueError("headers must list at least one TeX file")
    return Layout(
        layout_id,
        data["document"],
        data["name"],
        data["description"],
        headers,
        _assets(data.get("filters", []), folder, components, ".lua"),
        tuple(variables.items()),
        typography,
    )
