"""The ``typeup`` command."""

from __future__ import annotations

import argparse
import shutil
import sys
from collections.abc import Sequence
from pathlib import Path

from . import COMPONENTS, FILTER, HEADER, MPLSTYLE, TEMPLATES_DIR, __version__
from .config import load
from .engine.registry import registry
from .engine.resolver import LayoutError, resolve
from .meta import NoteMeta, iso_date
from .render import RenderError, combine_notes, render_note, render_report
from .tex import CompileError, compile_tex

TEMPLATES = sorted(p.stem for p in TEMPLATES_DIR.glob("*.tex"))
PATHS = {"filter": FILTER, "header": HEADER, "mplstyle": MPLSTYLE, "templates": TEMPLATES_DIR}
PATHS["report-filter"] = COMPONENTS / "reports/report.lua"
PATHS["report-header"] = COMPONENTS / "reports/report-header.tex"


def _date_arg(text: str) -> str:
    try:
        return iso_date(text)
    except ValueError as err:
        raise argparse.ArgumentTypeError(str(err)) from None


def _meta_flags(p: argparse.ArgumentParser) -> None:
    g = p.add_argument_group("header (overrides front matter and the file name)")
    g.add_argument("--course", default="", help='course name, e.g. "Linear Algebra"')
    g.add_argument("--label", default="", help='short label, e.g. "LA L01"')
    g.add_argument("--date", default="", help="YYYY-MM-DD, or any text to print as is")


def _render_flags(p: argparse.ArgumentParser) -> None:
    p.add_argument("--layout", metavar="ID", help="layout ID (see typeup layouts)")
    p.add_argument(
        "--no-file-links",
        action="store_true",
        help="keep links to local files relative instead of absolute (no local paths in the PDF)",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="typeup", description="Render study notes and reports from Markdown to PDF."
    )
    parser.add_argument("--version", action="version", version=f"typeup {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("layouts", help="list bundled layouts")
    p = sub.add_parser("render", help="one PDF per document")
    p.add_argument("notes", nargs="+", type=Path, metavar="FILE.md")
    p.add_argument(
        "--document", choices=("note", "report"), help="inferred from --layout, otherwise note"
    )
    p.add_argument("-o", "--out", type=Path, help="output PDF (one document only)")
    _meta_flags(p)
    _render_flags(p)

    p = sub.add_parser("combine", help="all dated notes of a folder in one PDF")
    p.add_argument("folder", type=Path, metavar="DIR")
    p.add_argument("-o", "--out", type=Path, required=True, help="output PDF")
    p.add_argument("--from", dest="start", type=_date_arg, metavar="YYYY-MM-DD")
    p.add_argument("--until", type=_date_arg, metavar="YYYY-MM-DD")
    p.add_argument("--title", default="", help="title page (default: Notes: <course>)")
    _meta_flags(p)
    _render_flags(p)

    p = sub.add_parser("tex", help="compile a .tex file with latexmk")
    p.add_argument("tex", type=Path, metavar="FILE.tex")
    p.add_argument("--name", default="", help="output file name, without .pdf")
    p.add_argument("--engine", choices=["pdf", "xe", "lua"], default="")
    p.add_argument("--png", action="store_true", help="page previews in build/preview/")
    p.add_argument("--clean", action="store_true", help="remove build/")

    p = sub.add_parser("template", help="copy a LaTeX template")
    p.add_argument("name", choices=TEMPLATES)
    p.add_argument("dest", type=Path, nargs="?", help="where to write it (default: stdout)")

    p = sub.add_parser("path", help="print where a bundled file is (for plain pandoc use)")
    p.add_argument("what", choices=sorted(PATHS))
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "layouts":
            print(f"{'LAYOUT':<24} {'DOCUMENT':<10} DESCRIPTION")
            for item in registry().values():
                print(f"{item.id:<24} {item.document:<10} {item.description}")
        elif args.command in ("render", "combine"):
            document = args.document if args.command == "render" else "note"
            selected = resolve(args.layout, document)
            if args.command == "render" and args.out and len(args.notes) > 1:
                print("typeup: --out works with one note only", file=sys.stderr)
                return 2
            if selected.document == "report":
                if args.course or args.label or args.date:
                    print("typeup: reports use YAML metadata, not note flags", file=sys.stderr)
                    return 2
                for source in args.notes:
                    print(f"ok: {render_report(source, args.out, layout=selected.id)}")
                return 0
            cfg = load()
            if args.layout:
                cfg.layout = args.layout
            if args.no_file_links:
                cfg.file_links = False
            flags = NoteMeta(course=args.course, label=args.label, date=args.date)
            if args.command == "render":
                for note in args.notes:
                    print(f"ok: {render_note(note, cfg, args.out, flags)}")
            else:
                out, notes = combine_notes(
                    args.folder,
                    args.out,
                    cfg,
                    args.start or "",
                    args.until or "",
                    args.title,
                    flags,
                )
                print(f"ok: {out} ({len(notes)} notes)")
        elif args.command == "tex":
            pdf = compile_tex(args.tex, args.name, args.engine, args.png, args.clean)
            if pdf:
                print(f"ok: {pdf}")
        elif args.command == "template":
            src = TEMPLATES_DIR / f"{args.name}.tex"
            if args.dest is None:
                sys.stdout.write(src.read_text(encoding="utf-8"))
            elif args.dest.exists():
                print(f"typeup: {args.dest} exists, not overwriting it", file=sys.stderr)
                return 1
            else:
                shutil.copyfile(src, args.dest)
                print(f"ok: {args.dest}")
        elif args.command == "path":
            print(PATHS[args.what])
    except LayoutError as err:
        print(f"typeup: {err}", file=sys.stderr)
        return 2
    except (RenderError, CompileError, ValueError) as err:
        print(f"typeup: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
