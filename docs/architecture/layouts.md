# Building a bundled layout

A document type defines what the source means. A layout defines how the
reader sees it. The CLI accepts either a layout ID or a document type.
Application code supplies Markdown, metadata and assets. Typeup handles
composition, pagination and PDF generation.

## Selection and rendering

1. The registry reads packaged `data/layouts/<family>/<name>/layout.toml`
   files in ID order, once per process. The two directory names form the ID.
   Use lowercase letters, digits and hyphens, beginning with a letter.
2. An explicit layout determines the document type. An incompatible
   `--document` or a report passed to `combine` fails before Pandoc starts.
   For notes, CLI layout takes precedence over config, then classic.
   `classic` and `d` resolve to `academic/classic` and `academic/margin`.
   `--document report` defaults to `reports/analytical` and skips note config.
3. The note processor prepares filename metadata, legends and optional
   combined-volume markers. Only notes enable local link rewriting.
   The report processor uses the source's front matter and fails on
   Pandoc warnings such as missing figures.
4. An immutable render specification holds the layout, source, resource
   directory, output, options and any initial filters. The renderer
   assembles Pandoc arguments and invokes XeLaTeX. For a combined volume
   the combine filter runs before the layout's ordered filters.

Python callers can keep importing `render_note`, `combine_notes` and
`render_report` from `typeup.render`. Use `Config(layout="academic/margin")`
for notes or `render_report(source, out, layout="reports/executive")`.
Use `typeup path` for header and filter locations in standalone Pandoc jobs.

## Add a design without editing Python

Create `src/typeup/data/layouts/reports/compact/layout.toml` in a checkout.
This example reuses the report vocabulary and changes section spacing.

```toml
schema = 1
document = "report"
name = "Compact"
description = "Shorter gaps between report sections"
headers = ["@reports/report-header.tex", "header.tex"]
filters = ["@reports/report.lua"]

[variables]
fontsize = "11pt"
```

Put this in `header.tex` beside the manifest.

```tex
\titlespacing*{\subsection}{0pt}{8pt}{3pt}
```

Run `uv run typeup layouts`, then
`uv run typeup render examples/report/report.md --layout reports/compact -o build/compact.pdf`.
Rebuild any installed wheel to distribute the layout.

## Manifest rules

- Schema 1 requires the five fields through `headers` above. Document types
  are `note` and `report`. The family directory is for organization only.
- List at least one TeX header and optionally an array of Lua filters.
  Each list runs in order. Relative paths start in this module and
  `@` starts in `data/components/`. Absolute paths and parent traversal
  are rejected. Only trusted, bundled assets belong here. Typeup does
  not discover filters from a user's document or current directory.
- Optional `variables` entries are strings passed with Pandoc's `-V`.
  For a note that uses the configured font, size, margin and line
  spacing, set `use_note_typography = true` before the variables table.
- For academic layouts put any annotation preprocessing before
  `@academic/marks.lua`. Set `typeup-run-in-labels = "true"` for labels
  that share a paragraph with the body. Set `typeup-narrow-column = "true"`
  to reserve extra room before a display followed by a table.
- For reports, reuse the report filter and override the title, metadata
  and metric macros in a later header. Keep amount labels short. Let
  long tables paginate. The shared `@common/folio.tex` requires fancyhdr
  and lastpage and supplies a ruled footer with page count.

## Review checklist

Use a synthetic example and include a module README, design reference
and preview. Add the example to the gallery build and test at least one
crowded page. Compare text, glyphs, link destinations, page counts and
positions with the existing layout. Inspect the result from a wheel as
well as the checkout. Run `make check` and `make gallery`. Keep any
new component local until another layout needs the same behavior.
