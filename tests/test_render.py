"""End to end: the example notes render to PDF (needs pandoc and XeLaTeX)."""

from __future__ import annotations

import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from typeup.cli import main
from typeup.config import Config
from typeup.render import combine_notes, dated_notes, default_output, render_note

from .conftest import EXAMPLES, needs_pandoc, needs_xelatex


def test_dated_notes_range() -> None:
    all_notes = dated_notes(EXAMPLES)
    assert [n.name[:10] for n in all_notes] == ["2026-01-14", "2026-01-21"]
    assert len(dated_notes(EXAMPLES, until="2026-01-14")) == 1
    assert len(dated_notes(EXAMPLES, start="2026-01-15")) == 1


@pytest.mark.parametrize("bad", ["zzz", "2026-02-30"])
def test_combine_rejects_bad_range(bad: str, capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as err:
        main(["combine", str(EXAMPLES), "-o", "x.pdf", "--from", bad])
    assert err.value.code == 2
    assert "--from" in capsys.readouterr().err
    with pytest.raises(ValueError):
        dated_notes(EXAMPLES, until=bad)


@needs_pandoc
@pytest.mark.parametrize(
    ("bounds", "count"),
    [
        ([], 2),
        (["--from", "2026-01-15"], 1),
        (["--until", "2026-01-14"], 1),
        (["--from", "2026-01-01", "--until", "2026-01-31"], 2),
    ],
)
def test_combine_cli_date_bounds_are_optional(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], bounds: list[str], count: int
) -> None:
    out = tmp_path / "all.tex"  # LaTeX output: no TeX run needed
    assert main(["combine", str(EXAMPLES), "-o", str(out), "--no-file-links", *bounds]) == 0
    assert f"({count} notes)" in capsys.readouterr().out


def test_default_output(tmp_path: Path) -> None:
    note = tmp_path / "a.md"
    assert default_output(note) == tmp_path / "a.pdf"
    (tmp_path / "pdf").mkdir()
    assert default_output(note) == tmp_path / "pdf" / "a.pdf"


def _copy_examples(tmp_path: Path) -> Path:
    dest = tmp_path / "LinearAlgebra" / "notes"
    shutil.copytree(EXAMPLES, dest, ignore=shutil.ignore_patterns("pdf"))
    return dest


@pytest.mark.tex
@needs_xelatex
def test_render_and_combine(tmp_path: Path) -> None:
    notes = _copy_examples(tmp_path)
    cfg = Config(file_links=False)
    for note in dated_notes(notes):
        pdf = render_note(note, cfg)
        assert pdf.read_bytes().startswith(b"%PDF")
    out, used = combine_notes(notes, tmp_path / "all.pdf", cfg)
    assert out.is_file() and len(used) == 2


@pytest.mark.tex
@needs_xelatex
def test_pdf_page_destinations(tmp_path: Path) -> None:
    if shutil.which("texlua") is None:
        pytest.skip("texlua not installed")
    note = tmp_path / "note.md"
    note.write_text(
        "[Upper](<Week one.PDF#page=3>)\n\n[Lower](week.pdf#page=12)\n\n[Start](week.pdf)\n"
    )
    (tmp_path / "pdf").mkdir()
    pdf = render_note(note, Config(file_links=True))
    assert pdf.parent == tmp_path / "pdf"
    # Read the PDF actions with TeX Live's PDF library. A URI can look
    # right in the LaTeX while silently losing its destination page.
    script = tmp_path / "destinations.lua"
    script.write_text(
        """local doc = pdfe.open(arg[1])
local links = pdfe.getpage(doc, 1).Annots
for i = 1, #links do
  local action = links[i].A
  if action.S == "GoToR" then print(action.F, action.D[1]) end
end
"""
    )
    targets = subprocess.check_output(["texlua", script, pdf], text=True).splitlines()
    # Remote destinations are zero-based. Each link has its own page.
    # The file is named from the folder of the PDF: Apple's viewers do
    # not resolve an absolute path.
    assert targets == ["../Week one.PDF\t2", "../week.pdf\t11", "../week.pdf\t0"]


@pytest.mark.tex
@needs_xelatex
def test_no_local_paths_in_pdf(tmp_path: Path) -> None:
    """With --no-file-links a note's PDF must not hold the local folder."""
    notes = _copy_examples(tmp_path)
    note = notes / "2026-01-14 LA L01 Vectors and spans.md"
    note.write_text(note.read_text() + "\nSee [the slides](../slides/week1.pdf).\n")
    out = tmp_path / "x.pdf"
    assert main(["render", "--no-file-links", str(note), "-o", str(out)]) == 0
    assert str(tmp_path).encode() not in out.read_bytes()


def _combined_latex(tmp_path: Path, notes: dict[str, str], cfg: Config | None = None) -> str:
    """Combine the notes and return pandoc's LaTeX (a .tex output: no TeX run)."""
    folder = tmp_path / "Course" / "notes"
    folder.mkdir(parents=True)
    for name, text in notes.items():
        (folder / name).write_text(text, encoding="utf-8")
    out, _ = combine_notes(folder, tmp_path / "all.tex", cfg or Config(file_links=False))
    return out.read_text(encoding="utf-8")


def _note(name: str, extra: str = "", front: str = "") -> str:
    return (
        (f"---\n{front}\n---\n" if front else "")
        + f"# {name}\n\n## Intro\n\nSee [slides] and a note[^1]. Back to [the intro](#intro).\n\n"
        + f"{extra}[slides]: https://{name}.example\n[^1]: Footnote {name}\n"
    )


@needs_pandoc
def test_combine_keeps_each_notes_references_and_footnotes(tmp_path: Path) -> None:
    out = _combined_latex(
        tmp_path, {"2026-01-01 one.md": _note("one"), "2026-01-08 two.md": _note("two")}
    )
    assert out.index("\\href{https://one.example}") < out.index("\\href{https://two.example}")
    assert "\\footnote{Footnote one}" in out and "\\footnote{Footnote two}" in out


@needs_pandoc
def test_combine_namespaces_anchors_per_note(tmp_path: Path) -> None:
    out = _combined_latex(
        tmp_path, {"2026-01-01 one.md": _note("one"), "2026-01-08 two.md": _note("two")}
    )
    assert "\\label{note1-intro}" in out and "\\label{note2-intro}" in out
    second = out[out.index("\\label{note2-two}") :]
    assert "\\hyperref[note2-intro]{the intro}" in second


@pytest.mark.tex
@needs_xelatex
@pytest.mark.parametrize("layout", ["classic", "d"])
def test_box_links_round_trip_in_each_note(tmp_path: Path, layout: str) -> None:
    """Check actual destinations, including two notes with identical IDs."""
    if shutil.which("pdftohtml") is None:
        pytest.skip("pdftohtml not installed")
    body = r"""# Rule

\newpage

::: {#result .theorem}
Statement. [Details](#details)
:::

\newpage

## Appendix

::: {#details .proof}
Argument. [Back](#result)
:::
"""
    for day in ("01", "02"):
        (tmp_path / f"2026-01-{day} note.md").write_text(body)
    cfg = Config(file_links=False, layout=layout)
    single = render_note(dated_notes(tmp_path)[0], cfg, out=tmp_path / "single.pdf")
    combined, _ = combine_notes(tmp_path, tmp_path / "all.pdf", cfg)
    for pdf, pages in [(single, [3, 2]), (combined, [4, 3, 7, 6])]:
        xml = subprocess.check_output(["pdftohtml", "-xml", "-stdout", "-i", pdf], text=True)
        links = [
            a.attrib["href"].split("#")[-1]
            for a in ET.fromstring(xml).iter("a")
            if "".join(a.itertext()) in {"Details", "Back"}
        ]
        assert links == [str(page) for page in pages]


@needs_pandoc
def test_combine_legend_wording_per_note(tmp_path: Path) -> None:
    notes = {
        "2026-01-01 one.md": _note("one", front="legend-added: from *note* one"),
        "2026-01-08 two.md": _note("two"),
    }
    out = _combined_latex(tmp_path, notes, Config(file_links=False, legend={"your": "mine"}))
    first = out[out.index("\\label{note1-one}") - 400 : out.index("\\label{note1-one}")]
    second = out[out.index("\\label{note2-two}") - 400 : out.index("\\label{note2-two}")]
    assert "\\renewcommand{\\addedrole}{from \\emph{note} one}" in first
    assert "\\let\\addedrole\\typeupdefaultaddedrole" in second
    # the config's wording is what the defaults are saved from
    top = out[: out.index("\\let\\typeupdefaultaddedrole")]
    assert "\\renewcommand{\\yourrole}{mine}" in top


@needs_pandoc
def test_missing_note(tmp_path: Path) -> None:
    assert main(["render", str(tmp_path / "nope.md")]) == 1


def test_path_command(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["path", "filter"]) == 0
    assert capsys.readouterr().out.strip().endswith("marks.lua")


def test_template_command(tmp_path: Path) -> None:
    dest = tmp_path / "hw.tex"
    assert main(["template", "homework", str(dest)]) == 0
    assert "\\begin{problem}" in dest.read_text()
    assert main(["template", "homework", str(dest)]) == 1  # no overwrite


def _table_at_page_break(filler: int) -> str:
    """A section with a pipe table, pushed down the page by filler text."""
    para = "Filler text that wraps across the line so the page fills up at a steady pace, " * 2
    rows = "\n".join(
        f"| Dist{i} | $p(1-p)^{{k}}$ | {i} | {2 * i} "
        "| a longer cell that may wrap onto a second line |"
        for i in range(12)
    )
    head = "| Name | PMF | Mean | Var | Notes |\n|---|---|---|---|---|\n"
    return (
        "# Repro\n\n" + (para + "\n\n") * filler + "## The table section\n\n" + head + rows + "\n"
    )


@pytest.mark.tex
@needs_xelatex
@pytest.mark.parametrize("filler", [26, 41])
def test_table_head_not_repeated_above_heading(tmp_path: Path, filler: int) -> None:
    """A table starting near a page break must not leave a copy of its head
    at the top of the next page, above its own heading (these filler sizes
    showed it with the soft \\needspace)."""
    if shutil.which("pdftotext") is None:
        pytest.skip("pdftotext not installed")
    note = tmp_path / "repro.md"
    note.write_text(_table_at_page_break(filler))
    out = tmp_path / "repro.pdf"
    assert main(["render", "--no-file-links", str(note), "-o", str(out)]) == 0
    text = subprocess.run(["pdftotext", str(out), "-"], capture_output=True, text=True).stdout
    lines = [line.strip() for line in text.splitlines()]
    assert lines.index("PMF") > lines.index("The table section")
