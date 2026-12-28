# Changelog

All notable changes to this project are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions
follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- `--layout reports/executive` renders the same report source with a serif
  headline, highlighted figures and numbered sections. See the [gallery](docs/gallery/).
- `typeup layouts` lists the bundled designs. Use `--layout academic/classic`,
  `academic/margin` or `reports/analytical` to select one by ID. The original
  aliases and document defaults still work.
- `render --document report` produces standalone A4 reports with summary
  figures, running headers and explicit page breaks.
- `render` and `combine` accept `--layout d` for serif notes with a wide
  outer margin, optional numbered steps and inline annotation labels.
- Local PDF links accept `#page=N` to open a specific page in the source.

### Changed

- Layout D keeps short questions beside their answers and groups nearby
  citations. Crowded references and tall notes move into the text.
- Roomier default spacing for easier reading: line spacing 1.25 (was 1.15),
  3 cm margins (was 2.3 cm), and a larger gap between paragraphs.

### Fixed

- Links to local PDFs open from viewers built on Apple's PDFKit, such as
  Skim. The path is now relative to the output folder. PDFKit does not
  resolve an absolute one and loses the page with it.
- Links to labelled content boxes, including theorem and proof blocks,
  now work in individual and combined PDFs.
- A table that starts near the bottom of a page no longer leaves a copy
  of its head at the top of the next page, above its own heading.
- Lists, tables, formulas and code that follow a labelled line in a
  blockquote stay inside that mark box instead of falling out into a
  plain quote.
- Tables inside mark and content boxes keep their bottom rule and the same
  stripes as tables outside a box.
- Combined PDFs read each note on its own, so notes that use the same
  reference link or footnote names (`[slides]`, `[^1]`) keep their own
  targets and text, links to `#anchors` stay in their note, and a note's
  `legend-…` front matter applies to that note only.
- Source labels escape every LaTeX special character: `^`, `~` and `\`
  no longer break the build.
- A box title that starts like a list, quote or heading (`1) Primal`,
  `(a) …`, `- …`, `> …`) no longer crashes the filter, and `# …` keeps
  its `#`: titles are always read as inline text.
- Config values of the wrong type (`file_links = "false"`,
  `mainfontoptions = "Scale=0.9"`, `legend = 12`) are rejected with an
  error naming the file and key, as is a config file that isn't valid TOML.
- A `YYYY-MM-DD` date that is not on the calendar (`2026-02-30`,
  `2026-13-01`) stops the render with a clear error instead of printing a
  wrong header or crashing the filter; `--from` and `--until` must be real
  dates.

## [0.1.0] - 2026-11-19

### Added

- pandoc Lua filter and LaTeX header for typed-up notes:
  - `[Added]` / `[Your mark]` / `[Unclear]` / source-label mark boxes and
    inline `.unclear` spans;
  - numbered content boxes (definition, theorem, example, exercise,
    proof and others);
  - a "How to read this note" legend, its wording settable per note or
    in the config;
  - keep-with-next page breaks;
  - striped tables with content-based column widths;
  - framed code blocks;
  - running headers with "page n / N" footers.
- `typeup render` and `typeup combine` (combined PDF of a date range, with
  a contents page and per-note headers).
- Header metadata from flags, YAML front matter or the
  `YYYY-MM-DD CODE L01 topic.md` file-name convention.
- Config file for font, size, margins, line spacing and file links;
  TeX Gyre Heros as the default font.
- `--no-file-links` to keep local paths out of shared PDFs.
- `typeup tex` (latexmk wrapper) and `homework` / `cheatsheet` LaTeX
  templates.
- `typeup.notes` matplotlib style.
- Example notes, their rendered PDFs, and CI that renders them.

[Unreleased]: https://github.com/jpcunhadias/typeup/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/jpcunhadias/typeup/releases/tag/v0.1.0
