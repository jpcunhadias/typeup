"""The Lua filter, checked on pandoc's LaTeX output (no TeX needed)."""

from __future__ import annotations

import subprocess

import pytest

from typeup import FILTER

from .conftest import needs_pandoc

pytestmark = needs_pandoc


def to_latex(markdown: str, *extra: str) -> str:
    cmd = ["pandoc", "--from=markdown+bracketed_spans", "--to=latex", f"--lua-filter={FILTER}"]
    return subprocess.run(
        [*cmd, *extra], input=markdown, capture_output=True, text=True, check=True
    ).stdout


@pytest.mark.parametrize(
    ("label", "env"),
    [("Added", "markadded"), ("Your mark", "markyour"), ("Unclear", "markunclear")],
)
def test_mark_boxes(label: str, env: str) -> None:
    out = to_latex(f"> **[{label}]** text\n")
    assert f"\\begin{{{env}}}" in out
    assert f"\\end{{{env}}}" in out
    assert f"[{label}]" not in out


def test_unclear_with_place() -> None:
    out = to_latex("> **[Unclear: page 4, line 2]** Reads as $x_i$.\n")
    assert "\\emph{page 4, line 2}:" in out


def test_source_label_is_escaped() -> None:
    out = to_latex("> **[Board photo #3 & 4]** text\n")
    assert "\\begin{marksource}{Board photo \\#3 \\& 4}" in out


def test_source_label_escapes_caret_tilde_backslash() -> None:
    out = to_latex("> **[Source ^ rev ~ a\\\\b]** text\n")
    assert (
        "\\begin{marksource}{Source \\textasciicircum{} rev \\textasciitilde{} "
        "a\\textbackslash{}b}" in out
    )


def test_several_marks_in_one_quote() -> None:
    out = to_latex("> **[Added]** one\n> **[Your mark]** two\n")
    assert out.index("markadded") < out.index("markyour")


def test_plain_quote_stays_a_quote() -> None:
    assert "\\begin{quote}" in to_latex("> just a quote\n")


def test_inline_unclear() -> None:
    assert "\\unclearinline{" in to_latex("the [$x_2$?]{.unclear} column\n")


def test_content_box_with_math_title() -> None:
    out = to_latex('::: {.theorem title="Weak duality for $c$"}\nBody.\n:::\n')
    assert "\\begin{nbtheorem}{Weak duality for \\(c\\)}" in out


@pytest.mark.parametrize(
    ("title", "latex"),
    [
        ("1) Primal", "1) Primal"),
        ("(1) Primal", "(1) Primal"),
        ("1. Primal", "1. Primal"),
        ("A) Part", "A) Part"),
        ("i) roman", "i) roman"),
        ("- note", "- note"),
        ("> quoted", "\\textgreater{} quoted"),
        ("# Heading", "\\# Heading"),
        ("1) *Key* step for $x$", "1) \\emph{Key} step for \\(x\\)"),
    ],
)
def test_box_title_that_looks_like_a_block_stays_text(title: str, latex: str) -> None:
    # Pandoc reads a lone "1) ..." or "- ..." as a list and "# ..." as a
    # heading; a title is always inline text, so the marker must survive.
    out = to_latex(f'::: {{.theorem title="{title}"}}\nBody.\n:::\n')
    assert f"\\begin{{nbtheorem}}{{{latex}}}" in out


@pytest.mark.parametrize(
    "title",
    [
        "Variância (distância dos dados à média)",
        "Passo seguinte: voltar à",
    ],
)
def test_box_title_keeps_accented_letters_whole(title: str) -> None:
    # "à" is C3 A0 in UTF-8, and Lua's %s matches the byte A0 under a UTF-8
    # locale, so whitespace clean-up must not use it on titles.
    out = to_latex(f'::: {{.definition title="{title}"}}\nBody.\n:::\n')
    assert title in out


def test_box_id_uses_pandoc_label_escaping() -> None:
    out = to_latex("::: {#résultat .theorem}\nBody.\n:::\n\n[Back](#résultat)\n")
    label = out.split(r"\hyperref[")[1].split("]")[0]
    assert out.index("nbtheorem") < out.index(r"\label{" + label + "}") < out.index("Body.")


def test_legend_and_proof() -> None:
    out = to_latex("::: legend\nx\n:::\n\n::: proof\ny\n:::\n")
    assert "\\begin{notelegend}" in out
    assert "\\begin{nbproof}{}" in out


def test_heading_kept_with_next() -> None:
    out = to_latex("# Title\n\ntext\n\n## Section\n\nmore text\n")
    before_section = out.split("\\subsection")[0]
    assert "\\needspace{" in before_section


def test_metadata_header() -> None:
    out = to_latex(
        "# T\n",
        "--metadata=course:Linear Algebra",
        "--metadata=label:LA L01",
        "--metadata=date:2026-01-14",
    )
    assert "\\renewcommand{\\notecourse}{Linear Algebra}" in out
    assert "\\renewcommand{\\notedate}{Wed 14 Jan 2026}" in out


def test_free_text_date_is_kept() -> None:
    out = to_latex("# T\n", "--metadata=date:Week 3")
    assert "\\renewcommand{\\notedate}{Week 3}" in out


def test_combine_marker() -> None:
    out = to_latex('::: {.typeup-note course="A & B" label="X L01" date="2026-01-21"}\n:::\n')
    assert "\\notebreak{A \\& B}{X L01}{Wed 21 Jan 2026}" in out


def test_file_links_stay_relative_without_notes_dir() -> None:
    out = to_latex("[the slides](../slides/week1.pdf)\n")
    assert "../slides/week1.pdf" in out


def test_legend_wording_from_metadata() -> None:
    out = to_latex("# T\n", "--metadata=legend-added:explained by the tutor")
    assert "\\renewcommand{\\addedrole}{explained by the tutor}" in out


def test_blocks_after_a_label_stay_in_the_box() -> None:
    md = (
        "> **[Added]** The steps:\n>\n> 1. one\n> 2. two\n>\n"
        "> | a | b |\n> |---|---|\n> | 1 | 2 |\n>\n> $$x = 1$$\n>\n> Last line.\n"
    )
    out = to_latex(md)
    box = out[out.index("\\begin{markadded}") : out.index("\\end{markadded}")]
    for part in ("\\begin{enumerate}", "\\begin{tabular}", "x = 1", "Last line."):
        assert part in box
    assert "\\begin{quote}" not in out


def test_next_label_starts_a_new_box() -> None:
    out = to_latex("> **[Added]** a\n>\n> - item\n>\n> **[Your mark]** b\n")
    assert out.index("\\end{markadded}") < out.index("\\begin{markyour}")
    assert out.index("item") < out.index("\\end{markadded}")


def test_table_in_content_box_is_a_tabular() -> None:
    out = to_latex("::: example\n| a | b |\n|---|---|\n| 1 | 2 |\n:::\n")
    assert "\\begin{tabular}" in out and "longtable" not in out
    assert out.index("\\bottomrule") < out.index("\\end{tabular}")


def test_table_outside_boxes_stays_a_longtable() -> None:
    assert "\\begin{longtable}" in to_latex("| a | b |\n|---|---|\n| 1 | 2 |\n")


def test_heading_before_table_uses_strict_needspace() -> None:
    out = to_latex("## Section\n\n| a | b |\n|---|---|\n| 1 | 2 |\n")
    assert "\\Needspace{" in out.split("\\subsection")[0]
    plain = to_latex("## Section\n\nSome text.\n")
    assert "\\Needspace{" not in plain


@pytest.mark.parametrize("date", ["2026-02-30", "2026-13-01", "2025-02-29"])
def test_impossible_date_stops_the_render(date: str) -> None:
    with pytest.raises(subprocess.CalledProcessError) as err:
        to_latex("# T\n", f"--metadata=date:{date}")
    assert "not a date on the calendar" in err.value.stderr


def test_leap_day_and_weekday() -> None:
    assert "{Thu 29 Feb 2024}" in to_latex("# T\n", "--metadata=date:2024-02-29")


def test_pdf_page_links(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TYPEUP_NOTES_DIR", "/Course/notes")
    monkeypatch.delenv("TYPEUP_OUTPUT_DIR", raising=False)
    out = to_latex(
        "[Notes](<../Week one.pdf#page=12>)\n\n"
        "[start](../Week%20one.pdf)\n\n"
        "[web](https://example.org/book.pdf#page=4)\n\n"
        "[literal](../file.pdf%23page=2)\n"
    )
    assert r"\href[page=12]{/Course/Week one.pdf}{Notes}" in out
    assert r"\href{/Course/Week one.pdf}{start}" in out
    assert r"https://example.org/book.pdf\#page=4" in out
    assert r"file:///Course/file.pdf\%23page\%3D2" in out


@pytest.mark.parametrize(
    ("output_dir", "path"),
    [
        ("/Course/notes/pdf", "../../Week one.pdf"),
        ("/Course", "Week one.pdf"),
        ("/Other/place", "../../Course/Week one.pdf"),
        ("/Course/Week one.pdf", "../Week one.pdf"),
    ],
)
def test_pdf_links_are_relative_to_the_output_folder(
    monkeypatch: pytest.MonkeyPatch, output_dir: str, path: str
) -> None:
    monkeypatch.setenv("TYPEUP_NOTES_DIR", "/Course/notes")
    monkeypatch.setenv("TYPEUP_OUTPUT_DIR", output_dir)
    out = to_latex("[Notes](<../Week one.pdf#page=12>)\n\n[photo](../board.jpg)\n")
    assert rf"\href[page=12]{{{path}}}{{Notes}}" in out
    # a viewer hands any other file to the system by its full URL
    assert "file:///Course/board.jpg" in out


def test_private_pdf_page_links(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("TYPEUP_NOTES_DIR", raising=False)
    out = to_latex("[p. 10](../week.pdf#page=12)\n")
    assert r"\href{../week.pdf\#page=12}" in out


@pytest.mark.parametrize("page", ["0", "-1", "xyz", "2147483648"])
def test_invalid_pdf_page(monkeypatch: pytest.MonkeyPatch, page: str) -> None:
    monkeypatch.setenv("TYPEUP_NOTES_DIR", "/Course/notes")
    with pytest.raises(subprocess.CalledProcessError) as err:
        to_latex(f"[source](../book.pdf#page={page})\n")
    assert "typeup: invalid PDF page" in err.value.stderr
