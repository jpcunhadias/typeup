# Roadmap for modular layouts

## Milestone 1 · Notes and reports

Typeup renders Markdown through Pandoc, Lua and XeLaTeX. The first three
layouts give us a baseline for the next milestone. These commands work
today.

| Layout | Try it | What the layout owns |
|---|---|---|
| [Classic](images/page-1.png) | `typeup render note.md` | Configurable typography, numbered boxes, marks and a legend |
| [Margin notes](images/layout-d.png) | `typeup render note.md --layout d` | A4 text and margin columns, steps, question placement and overflow |
| [Analytical report](images/report.png) | `typeup render report.md --document report` | Running period and date, summary figures, aligned tables and explicit page breaks |

The [report example](reports.md) uses invented household figures. The
calling application calculates the figures, chooses the narrative and
prepares charts. Typeup receives Markdown, YAML metadata and assets. The
same report format can carry service metrics or experiment results.

## Milestone 2 · Bundled layout modules

**Proposal.** Keep the authoring format stable while making it possible to
add a layout without editing the Python renderer. All names and commands
below are design targets.

### Audit and compatibility

| Current code | Proposed layout | Behavior to preserve |
|---|---|---|
| `notes-header.tex` and `marks.lua` | `academic/classic` | Default note, file name metadata, config, link destinations and combined notes |
| `layout-d.tex` and `layout-d.lua` layered on classic | `academic/margin` | Run the layout filter before marks, retain in-flow fallback and reset steps per note |
| `report-header.tex` and `report.lua` | `reports/analytical` | Ignore note settings, resolve assets beside the source and continue long tables across pages |

Document types define input and capabilities. A note can belong to a
combined volume. A report can have a summary. Layouts define placement
and presentation for one document type. Keep fonts and colours local
until two layouts need the same independently selectable theme.

### Proposed interface

A directory under `src/typeup/data/layouts/<family>/<name>/` contains a
manifest and its renderer assets. Use the directory name as the stable
layout ID. For example, an analytical report might declare the following.

```toml
# layout.toml
document = "report"
description = "A4 report with summary figures and full-width tables"
headers = ["header.tex"]
filters = ["report.lua"]
```

Discover bundled manifests using package resources. Validate document
types, file paths and filter order before invoking Pandoc. Resolve shared
assets from a documented package directory. The host application supplies
the data. The layout supplies presentation. Do not load executable filters
from the working directory or a Markdown file.

- Keep `classic` and `d` as aliases, including in the config file.
- Keep the default note and the existing `--document report` selection.
- An explicit layout wins over configured defaults. Infer the document
  from its layout when unspecified. Explain conflicting flags and reject
  unsupported combinations before rendering.
- Keep `typeup path` usable for plain Pandoc workflows. Preserve filter
  order in combined notes, including the initial `combine.lua` pass.

### Implementation sequence

1. **Capture the baseline.** Render each example from a checkout and a
   wheel. Record text, page counts, key positions, glyphs and link targets.
   Inspect both a sparse and a crowded page.
2. **Add discovery.** Implement the manifest reader, selection rules and
   `typeup layouts`. Test missing assets, invalid IDs and legacy flags.
3. **Migrate one layout at a time.** Start with the independent report,
   then classic, then margin notes. Compare each result with its baseline
   before changing the next layout.
4. **Extract shared components.** Start with common page numbering and
   header rules. Keep domain-specific blocks in the relevant document
   family. Extract a component when two implementations agree on behavior.
5. **Publish a gallery.** Pair each layout with a short README, synthetic
   source, reproducible assets and preview. Include the command, intended
   use, constraints and design references.
6. **Prove the interface.** Add a fourth layout using only the documented
   module files. Verify it works from an installed wheel with no change to
   the renderer and that every legacy command still passes.

Allow roughly 22–33 hours for the architecture, migration and catalogue.
Review the manifest and compatibility rules before implementation.

## Design experiments

Choose one reading task for each experiment. Record a publication name,
edition or link, the design detail worth studying and an original
implementation using synthetic material.

| Candidate | References to explore | Test of the design |
|---|---|---|
| One-page executive summary | Annual reports and editorial data briefings | Find the main change, its cause and one caveat at a glance |
| Revision sheet | University formula sheets and field guides | Locate a definition or exception while solving a problem |
| Research report | Statistical bulletins and equity research | Compare a chart with its assumptions and data source |

Start with the executive summary and reuse an existing report source to
test how far layout alone can change the reading experience. Revisit
independent themes, external plugins and HTML after the bundled interface
has worked for a fourth layout.
