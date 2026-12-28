"""Assemble a complete render request before invoking Pandoc."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from .manifest import Layout

MIN_PANDOC = (3, 0)


class RenderError(RuntimeError):
    """pandoc or LaTeX failed; the message says why."""


def pandoc_version(pandoc: str = "pandoc") -> tuple[int, ...]:
    exe = shutil.which(pandoc)
    if exe is None:
        raise RenderError("pandoc not found: install pandoc 3 or newer (https://pandoc.org)")
    out = subprocess.run([exe, "--version"], capture_output=True, text=True, check=True).stdout
    m = re.match(r"pandoc(?:\.exe)? (\d+(?:\.\d+)*)", out)
    if not m:
        raise RenderError(f"cannot read the pandoc version from: {out.splitlines()[0]}")
    version = tuple(int(x) for x in m.group(1).split("."))
    if version < MIN_PANDOC:
        raise RenderError(f"pandoc {m.group(1)} is too old: typeup needs 3.0 or newer")
    return version


@dataclass(frozen=True)
class RenderSpec:
    layout: Layout
    source: Path
    out: Path
    resources: Path
    options: tuple[str, ...] = ()
    first_filters: tuple[Path, ...] = ()
    file_links: bool = False

    def arguments(self) -> list[str]:
        return [
            str(self.source),
            "--from=markdown+bracketed_spans",
            "--pdf-engine=xelatex",
            *(f"--include-in-header={p}" for p in self.layout.headers),
            *(f"--variable={key}:{value}" for key, value in self.layout.variables),
            *(f"--lua-filter={p}" for p in self.first_filters + self.layout.filters),
            *self.options,
            f"--resource-path={self.resources}",
            f"--output={self.out}",
        ]

    def render(self) -> Path:
        pandoc_version()
        self.out.parent.mkdir(parents=True, exist_ok=True)
        _run_pandoc(self)
        return self.out


def _run_pandoc(spec: RenderSpec) -> None:
    """Run pandoc; on success print only its own warnings (missing glyphs too)."""
    env = dict(os.environ)
    env.pop("TYPEUP_NOTES_DIR", None)
    env.pop("TYPEUP_OUTPUT_DIR", None)
    if spec.file_links:
        env["TYPEUP_NOTES_DIR"] = str(spec.resources.resolve())
        # resolved: a viewer opens the PDF from its real folder, not from
        # a symlink to it
        env["TYPEUP_OUTPUT_DIR"] = str(spec.out.parent.resolve())
    proc = subprocess.run(["pandoc", *spec.arguments()], capture_output=True, text=True, env=env)
    if proc.returncode != 0:
        # a filter's own error (a bad date, say) without the Lua traceback
        for line in proc.stderr.splitlines():
            if line.startswith("typeup: "):
                raise RenderError(line.removeprefix("typeup: "))
        raise RenderError(proc.stderr.strip() or f"pandoc exited with {proc.returncode}")
    for line in proc.stderr.splitlines():
        if "WARNING" in line or "Missing character" in line:
            print(line, file=sys.stderr)


def default_output(note: Path) -> Path:
    """``pdf/<name>.pdf`` beside the note if that folder exists, else beside it."""
    pdf_dir = note.parent / "pdf"
    return (pdf_dir if pdf_dir.is_dir() else note.parent) / f"{note.stem}.pdf"
