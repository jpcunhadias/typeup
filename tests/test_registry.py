from pathlib import Path

import pytest

from typeup import COMBINE_FILTER
from typeup.cli import main
from typeup.engine.registry import discover, registry
from typeup.engine.renderer import RenderSpec
from typeup.engine.resolver import resolve

from .conftest import needs_pandoc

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


def test_catalogue_and_aliases(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["layouts"]) == 0
    rows = capsys.readouterr().out.splitlines()[1:]
    assert [row.split()[0] for row in rows] == sorted(registry())
    assert resolve() is resolve("classic") is resolve("academic/classic")
    assert resolve("d") is resolve("academic/margin")
    assert resolve(document="report") is resolve("reports/analytical")


@pytest.mark.parametrize(
    "args",
    [
        ["render", "note.md", "--document", "note", "--layout", "reports/analytical"],
        ["combine", ".", "-o", "out.pdf", "--layout", "reports/analytical"],
        ["render", "note.md", "--layout", "unknown"],
        ["render", "note.md", "--layout", "reports/analytical", "--course", "Course"],
    ],
)
def test_conflicts_before_pandoc(args: list[str], capsys: pytest.CaptureFixture[str]) -> None:
    assert main(args) == 2
    assert "typeup:" in capsys.readouterr().err


def test_combined_margin_filter_order(tmp_path: Path) -> None:
    spec = RenderSpec(
        resolve("d"),
        tmp_path / "a.md",
        tmp_path / "a.pdf",
        tmp_path,
        first_filters=(COMBINE_FILTER,),
    )
    filters = [Path(arg).name for arg in spec.arguments() if arg.startswith("--lua-filter=")]
    assert filters == ["combine.lua", "layout.lua", "marks.lua"]


@needs_pandoc
def test_layout_selection_without_report_config(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config = tmp_path / "settings.toml"
    monkeypatch.setenv("TYPEUP_CONFIG", str(config))
    source = tmp_path / "body.md"
    source.write_text("---\ntitle: Test\n---\n\n## Example {.step}")
    out = tmp_path / "result.tex"
    args = ["render", str(source), "-o", str(out)]
    config.write_text('layout = "academic/margin"')
    assert main(args) == 0 and r"\notestep{01}" in out.read_text()
    assert main([*args, "--layout", "academic/classic"]) == 0
    assert r"\notestep{01}" not in out.read_text()
    config.write_text("invalid TOML")
    assert main([*args, "--layout", "reports/analytical"]) == 0
    assert r"\reporttitle{Test}" in out.read_text()


@pytest.mark.parametrize("key", ["header", "filter", "report-header", "report-filter"])
def test_legacy_paths(key: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["path", key]) == 0
    assert Path(capsys.readouterr().out.strip()).is_file()
