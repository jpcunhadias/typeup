"""Note metadata, configurable typography and combined volumes."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from .. import COMBINE_FILTER
from ..config import Config
from ..engine.manifest import Layout
from ..engine.renderer import RenderError, RenderSpec, default_output, pandoc_version
from ..engine.resolver import resolve
from ..meta import NoteMeta, from_path, iso_date, note_date


def typography(layout: Layout, cfg: Config) -> tuple[str, ...]:
    if not layout.use_note_typography:
        return ()
    return (
        f"--variable=mainfont:{cfg.mainfont}",
        f"--variable=fontsize:{cfg.fontsize}",
        f"--variable=geometry:margin={cfg.margin}",
        f"--variable=linestretch:{cfg.linestretch}",
        *(f"--variable=mainfontoptions:{opt}" for opt in cfg.mainfontoptions),
    )


def meta_args(meta: NoteMeta) -> list[str]:
    """-M flags: they override the note's front matter."""
    return [f"--metadata={k}:{v}" for k, v in vars(meta).items() if v]


def _quote(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def defaults_file(folder: Path, cfg: Config, meta: NoteMeta) -> Path:
    """Metadata that a note's own front matter overrides: the header values
    from its path and the config's legend wording, as a YAML file."""
    values = {k: v for k, v in vars(meta).items() if v}
    values |= {f"legend-{k}": v for k, v in cfg.legend.items()}
    path = folder / "defaults.yaml"
    path.write_text("".join(f"{k}: {_quote(v)}\n" for k, v in values.items()), encoding="utf-8")
    return path


def render_note(
    note: Path, cfg: Config, out: Path | None = None, flags: NoteMeta | None = None
) -> Path:
    """Render one note. The header comes from ``flags``, then the note's front
    matter, then its path (the path's values go in as a metadata file, which
    front matter overrides)."""
    if not note.is_file():
        raise RenderError(f"no such note: {note}")
    layout = resolve(cfg.layout, "note")
    with tempfile.TemporaryDirectory() as tmp:
        derived = defaults_file(Path(tmp), cfg, from_path(note))
        return RenderSpec(
            layout=layout,
            source=note,
            out=out or default_output(note),
            resources=note.parent,
            file_links=cfg.file_links,
            options=(
                *typography(layout, cfg),
                f"--metadata-file={derived}",
                *meta_args(flags or NoteMeta()),
            ),
        ).render()


_META_TEMPLATE = "$course$\x1f$label$\x1f$date$\n"


def front_matter_meta(note: Path) -> NoteMeta:
    """course / label / date as set in the note's own front matter."""
    with tempfile.TemporaryDirectory() as tmp:
        tpl = Path(tmp) / "meta.plain"
        tpl.write_text(_META_TEMPLATE, encoding="utf-8")
        proc = subprocess.run(
            ["pandoc", str(note), "--to=plain", f"--template={tpl}"],
            capture_output=True,
            text=True,
            check=False,
        )
    if proc.returncode != 0:
        raise RenderError(proc.stderr.strip())
    course, label, date = (proc.stdout.rstrip("\n").split("\x1f") + ["", "", ""])[:3]
    return NoteMeta(course=course.strip(), label=label.strip(), date=date.strip())


def dated_notes(folder: Path, start: str = "", until: str = "") -> list[Path]:
    """The notes in ``folder`` whose names start with a date in the range."""
    for bound in (start, until):
        if bound:
            iso_date(bound)
    notes = []
    for f in sorted(folder.glob("*.md")):
        d = note_date(f)
        if d and (not start or d >= start) and (not until or d <= until):
            notes.append(f)
    return notes


def combine_notes(
    folder: Path,
    out: Path,
    cfg: Config,
    start: str = "",
    until: str = "",
    title: str = "",
    flags: NoteMeta | None = None,
) -> tuple[Path, list[Path]]:
    """All dated notes in a folder, in date order, in one PDF with a contents
    page; each note starts on a new page with its own header."""
    if not folder.is_dir():
        raise RenderError(f"no such folder: {folder}")
    layout = resolve(cfg.layout, "note")
    pandoc_version()
    notes = dated_notes(folder, start, until)
    if not notes:
        raise RenderError(
            f"no dated notes in {folder} between {start or 'the start'} and {until or 'the end'}"
        )
    parts = []
    for note in notes:
        meta = from_path(note).merged(front_matter_meta(note)).merged(flags or NoteMeta())
        attrs = " ".join(f"{k}={_quote(v)}" for k, v in vars(meta).items() if v)
        # combine.lua reads the note on its own (so its references, footnotes
        # and legend wording stay its own) and puts it after the marker;
        # marks.lua turns the marker into \notebreak: a new page, numbering
        # restarted and this note's header
        src = _quote(str(note.resolve()))
        parts.append(f"::: {{.typeup-note src={src} {attrs}}}\n:::\n\n")
    span = f"{note_date(notes[0])} to {note_date(notes[-1])}"
    if not title:
        course = from_path(notes[0]).course
        title = f"Notes: {course}" if course else "Notes"
    with tempfile.TemporaryDirectory() as tmp:
        combined = Path(tmp) / "combined.md"
        combined.write_text("".join(parts), encoding="utf-8")
        RenderSpec(
            layout=layout,
            source=combined,
            out=out,
            resources=folder,
            file_links=cfg.file_links,
            first_filters=(COMBINE_FILTER,),
            options=(
                *typography(layout, cfg),
                f"--metadata-file={defaults_file(Path(tmp), cfg, NoteMeta())}",
                "--toc",
                "--toc-depth=1",
                f"--metadata=title:{title}",
                f"--metadata=date:{span}",
            ),
        ).render()
    return out, notes
