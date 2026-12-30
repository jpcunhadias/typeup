"""Standalone reports have their own metadata, style and pagination."""

import re
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from typeup.cli import main
from typeup.render import RenderError, render_report

from .conftest import ROOT, needs_pandoc, needs_xelatex

EXAMPLE = ROOT / "examples/report/report.md"
needs_poppler = pytest.mark.skipif(not shutil.which("pdftotext"), reason="needs pdftotext")


@needs_pandoc
def test_report_ignores_note_settings(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    config = tmp_path / "config.toml"
    config.write_text('layout = "invalid"')
    monkeypatch.setenv("TYPEUP_CONFIG", str(config))
    source = tmp_path / "2026-01-01 LA L01 Test.md"
    source.write_text(
        "---\ntitle: 'Sales & usage'\nperiod: Q4\n---\n\n"
        "::: theorem\nPlain text.\n:::\n\n[Link](relative.pdf)\n"
    )
    out = tmp_path / "output.tex"
    args = ["render", str(source), "--document", "report", "-o", str(out)]
    assert main(args) == 0
    tex = out.read_text()
    assert r"\reporttitle{Sales \& usage}" in tex and r"\reportmeta{Q4}" in tex
    assert "nbtheorem" not in tex and "notecourse" not in tex
    assert str(tmp_path) not in tex and "relative.pdf" in tex
    assert main([*args, "--layout", "d"]) == 2
    assert main(["render", str(source), "-o", str(out)]) == 1


@needs_pandoc
def test_report_title_reaches_pdf_metadata(tmp_path: Path) -> None:
    source = tmp_path / "report.md"
    source.write_text("---\ntitle: 'Sales & *usage*'\n---\n\nText.\n")
    out = tmp_path / "output.tex"
    assert main(["render", str(source), "--document", "report", "-o", str(out)]) == 0
    tex = out.read_text()
    assert r"pdftitle={Sales \& usage}" in tex
    assert r"\reporttitle{Sales \& \emph{usage}}" in tex and r"\maketitle" not in tex


@needs_pandoc
@pytest.mark.parametrize(
    ("front_matter", "field"),
    [
        ("title: true", "title"),
        ("period: [Q3, Q4]", "period"),
        ("summary: none yet", "summary"),
        ("summary:\n  - just text", "summary"),
        ("summary:\n  - label: Open\n    value: true", "summary value"),
    ],
)
def test_report_names_bad_front_matter(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], front_matter: str, field: str
) -> None:
    source = tmp_path / "report.md"
    source.write_text(f"---\n{front_matter}\n---\n\nText.\n")
    out = tmp_path / "output.tex"
    assert main(["render", str(source), "--document", "report", "-o", str(out)]) == 1
    err = capsys.readouterr().err
    assert err.startswith(f"typeup: report field '{field}' must be")
    assert "traceback" not in err and not out.exists()


@pytest.mark.tex
@needs_xelatex
@needs_poppler
def test_report_pdf(tmp_path: Path) -> None:
    pdf = tmp_path / "output/report.pdf"
    assert main(["render", str(EXAMPLE), "--document", "report", "-o", str(pdf)]) == 0
    text = subprocess.check_output(["pdftotext", "-layout", pdf, "-"], text=True)
    first, second = [" ".join(page.split()) for page in text.split("\f") if page.strip()]
    for i, page in enumerate((first, second), 1):
        assert "November 2026" in page and "Generated 2026-12-01" in page
        assert f"{i} / 2" in page
    assert "Monthly finances" in first and "Household overview" in first
    assert "€2,840.00" in first and "Housing" in first and "Euros" in first
    assert "Breakdown and outlook" not in first
    assert "Breakdown and outlook" in second and "R$ 5.8000" in second
    assert str(ROOT).encode() not in pdf.read_bytes()
    info = subprocess.check_output(["pdfinfo", pdf], text=True)
    assert re.search(r"(?m)^Title:\s+Monthly finances$", info)
    doc = ET.fromstring(subprocess.check_output(["pdftotext", "-bbox", pdf, "-"]))
    second_page = doc.findall(".//{*}page")[1]
    assert float(second_page.attrib["width"]) == pytest.approx(595, abs=1)
    words = second_page.findall(".//{*}word")
    edges = [float(w.attrib["xMax"]) for w in words if w.text in ("€850.00", "€250.00")]
    assert len(edges) == 2 and edges[0] == pytest.approx(edges[1], abs=0.1)


@pytest.mark.tex
@needs_xelatex
@needs_poppler
@pytest.mark.parametrize("layout", ["reports/analytical", "reports/executive"])
def test_long_report_table_continues(tmp_path: Path, layout: str) -> None:
    source = tmp_path / "report.md"
    source.write_text(
        "| Name | Value |\n|:---|---:|\n" + "".join(f"| Item{i} | {i} |\n" for i in range(120))
    )
    pdf = render_report(source, layout=layout)
    text = subprocess.check_output(["pdftotext", pdf, "-"], text=True)
    assert text.count("Name") >= 3 and text.count("Item") == 120
    source.write_text("![](absent.pdf)")
    with pytest.raises(RenderError):
        render_report(source, tmp_path / "missing.pdf", layout=layout)


@pytest.mark.tex
@needs_xelatex
@needs_poppler
def test_same_content_in_both_designs(tmp_path: Path) -> None:
    def extract(layout: str) -> str:
        pdf = tmp_path / f"{layout}.pdf"
        assert main(["render", str(EXAMPLE), "--layout", f"reports/{layout}", "-o", str(pdf)]) == 0
        text = subprocess.check_output(["pdftotext", "-layout", pdf, "-"], text=True)
        assert len([page for page in text.split("\f") if page.strip()]) == 2
        # The analytical layout sometimes hyphenates "household" over a line break.
        return re.sub(r"(?<=\w)-\n\s*(?=[a-z])", "", text)

    analytical = extract("analytical")
    executive = extract("executive")
    assert re.findall(r"(?m)^\s*(0\d) +", executive) == [f"{i:02}" for i in range(1, 9)]
    assert re.sub(r"(?m)^ *0\d +", "", executive).split() == analytical.split()
