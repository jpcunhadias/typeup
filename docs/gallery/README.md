# Layout gallery

Each pair uses one Markdown source. Click a preview for a full-size page.
Run `typeup layouts` to see the designs bundled in your installation.

## Study notes

| [Classic](../../src/typeup/data/layouts/academic/classic/) | [Margin](../../src/typeup/data/layouts/academic/margin/) |
|---|---|
| [![Classic projection note](classic.png)](classic.png) | [![Projection note with margin questions](margin.png)](margin.png) |
| The full text column leaves room for formulas and labelled boxes. | A narrower column puts questions beside the paragraphs they refer to. |

Try the [projection example](../../examples/gallery/projections.md).

```sh
typeup render examples/gallery/projections.md --layout academic/classic -o classic.pdf
typeup render examples/gallery/projections.md --layout academic/margin -o margin.pdf
```

## Reports

| [Analytical](../../src/typeup/data/layouts/reports/analytical/) | [Executive](../../src/typeup/data/layouts/reports/executive/) |
|---|---|
| [![Analytical overview](analytical.png)](analytical.png) | [![Executive overview](executive.png)](executive.png) |
| A compact overview and aligned tables for comparing figures. | A serif headline, shaded figures and numbered sections for scanning a briefing. |

Try the [fictional monthly report](../../examples/report/report.md).
Both versions preserve all sections, charts, explicit breaks and table rows.

```sh
typeup render examples/report/report.md --layout reports/analytical -o analytical.pdf
typeup render examples/report/report.md --layout reports/executive -o executive.pdf
```

## Reproduce the gallery

Run `make gallery` from the checkout with Poppler installed. It creates PDFs
and first-page PNGs in `build/gallery/`. To use a particular installation,
set `TYPEUP` to its executable. Inspect the pages before copying the four
PNGs into this directory. The note previews use default settings and
TeX Live fonts. Font substitution can change line breaks.

[Build a layout](../architecture/layouts.md) · [Design references](../design-references/)
