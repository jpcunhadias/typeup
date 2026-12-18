"""Opt-in Layout D, for individual notes and combined volumes."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from typeup.cli import main
from typeup.config import Config
from typeup.render import combine_notes, render_note

from .conftest import needs_pandoc, needs_xelatex

pytestmark = needs_pandoc

NOTE = """# The slope

## Check the sign {.step}

::: question
**My question**
Why only one side?
:::

At the left endpoint only positive steps are feasible.

::: {#rule .theorem title="Theorem 8.14"}
The slope is nonnegative. [Proof](#details)
:::

## Appendix

::: {#details .proof}
Divide by the positive step. [Return](#rule)
:::
"""


def test_layout_cli_and_config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    note = tmp_path / "note.md"
    note.write_text(NOTE)
    out = tmp_path / "note.tex"
    config = tmp_path / "config.toml"
    config.write_text('mainfont = "Custom Font"\nlayout = "d"\n')
    monkeypatch.setenv("TYPEUP_CONFIG", str(config))
    args = ["render", str(note), "-o", str(out)]
    assert main(args) == 0
    tex = out.read_text()
    assert "Custom Font" not in tex
    assert r"\begin{notepair}" in tex and r"\noteside{noterust}" in tex
    assert r"\notestep{01}" in tex
    assert main([*args, "--layout", "classic"]) == 0
    classic = out.read_text()
    assert "Custom Font" in classic and "notepair" not in classic
    assert "Why only one side?" in classic


def test_layout_d_reserves_space_before_mark(tmp_path: Path) -> None:
    note = tmp_path / "note.md"
    note.write_text("> **[Added]** The steps:\n>\n> - One\n> - Two\n")
    tex = render_note(note, Config(layout="d"), tmp_path / "note.tex").read_text()
    assert tex.index(r"\needspace{6") < tex.index(r"\begin{markadded}") < tex.index("The steps")


def test_display_before_table_reserves_space_for_the_head(tmp_path: Path) -> None:
    note = tmp_path / "note.md"
    note.write_text("## Values\n\nCompute:\n\n$$x^2$$\n\n| x | y |\n|---|---|\n| 2 | 4 |\n")
    tex = render_note(note, Config(layout="d"), tmp_path / "note.tex").read_text()
    assert tex.index(r"\Needspace{14") < tex.index(r"\subsection{Values}")


def test_margin_links_and_inline_fallback(tmp_path: Path) -> None:
    note = tmp_path / "note.md"
    long_text = "lengthy " * 40
    note.write_text(
        "::: aside\n[Source](slides.pdf#page=3)\n:::\n\nShort paragraph.\n\n"
        f"::: question\n{long_text}\n:::\n\nAnother paragraph.\n\n"
        "::: aside\nNext to a list.\n:::\n\n- Item\n"
    )
    tex = render_note(note, Config(layout="d"), tmp_path / "note.tex").read_text()
    assert tex.count(r"\begin{notepair}") == 1
    assert r"\noteside{addedframe}" in tex and r"\href[page=3]" in tex
    assert tex.split().count("lengthy") == 40 and "Next to a list." in tex


@pytest.mark.tex
@needs_xelatex
def test_layout_d_pdf_and_combined_steps(tmp_path: Path) -> None:
    if shutil.which("pdftotext") is None:
        pytest.skip("pdftotext not installed")
    cfg = Config(layout="d")
    for day in ("01", "02"):
        note = tmp_path / f"2026-01-{day} LA L01 Note.md"
        note.write_text(NOTE)
    single = render_note(note, cfg)
    combined, _ = combine_notes(tmp_path, tmp_path / "all.pdf", cfg)
    for pdf, count in [(single, 1), (combined, 2)]:
        text = subprocess.check_output(["pdftotext", "-layout", pdf, "-"], text=True)
        words = " ".join(text.split())
        assert words.count("01 Check the sign") == count
        assert words.count("Theorem 8.14") == count and "Theorem 1" not in words
        assert words.count("My question") == count
        assert words.count("Appendix") == count
