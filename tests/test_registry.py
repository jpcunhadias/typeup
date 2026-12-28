from pathlib import Path

import pytest

from typeup.engine.registry import discover

MANIFEST = """
schema = 1
document = "note"
name = "New"
description = "A new design"
headers = ["@notes/base.tex", "local.tex"]
filters = ["first.lua", "second.lua"]
[variables]
fontsize = "10pt"
"""


@pytest.fixture
def module(tmp_path: Path) -> Path:
    folder = tmp_path / "layouts/family/new"
    folder.mkdir(parents=True)
    for name in ("local.tex", "first.lua", "second.lua"):
        (folder / name).touch()
    base = tmp_path / "components/notes/base.tex"
    base.parent.mkdir(parents=True)
    base.touch()
    (folder / "layout.toml").write_text(MANIFEST)
    return folder


def test_discovery_preserves_order(tmp_path: Path, module: Path) -> None:
    layout = discover(tmp_path)["family/new"]
    assert layout.headers == (tmp_path / "components/notes/base.tex", module / "local.tex")
    assert layout.filters == (module / "first.lua", module / "second.lua")
    assert layout.variables == (("fontsize", "10pt"),)


@pytest.mark.parametrize(
    ("old", "new", "error"),
    [
        ("schema = 1", "schema = true", "schema"),
        ("schema = 1", "schema = 2", "schema"),
        ("document =", "typo =", "missing"),
        ('"note"', '"other"', "document"),
        ("local.tex", "../escape.tex", "stay inside"),
        ("first.lua", "/outside.lua", "stay inside"),
        ("@notes/base.tex", "@../base.tex", "stay inside"),
        ("local.tex", "absent.tex", "missing asset"),
        ("first.lua", "wrong.tex", "lua"),
        ('"10pt"', "10", "variables"),
        ("[variables]", "typo = true", "unknown"),
        ("schema = 1", "schema = ", "layout.toml"),
    ],
)
def test_bad_manifest(tmp_path: Path, module: Path, old: str, new: str, error: str) -> None:
    (module / "layout.toml").write_text(MANIFEST.replace(old, new))
    with pytest.raises(ValueError, match=error):
        discover(tmp_path)


def test_asset_symlink_cannot_escape(tmp_path: Path, module: Path) -> None:
    (module / "redirect.tex").symlink_to(tmp_path / "components/notes/base.tex")
    (module / "layout.toml").write_text(MANIFEST.replace("local.tex", "redirect.tex"))
    with pytest.raises(ValueError, match="stay inside"):
        discover(tmp_path)
