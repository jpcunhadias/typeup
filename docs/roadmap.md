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

The three original layouts now use bundled manifests. The fourth layout,
`reports/executive`, reuses the analytical source and filter. Its TeX
header changes the visual hierarchy and retains the full report.

- [Compare the designs](gallery/) and reproduce them with `make gallery`.
- [Build another module](architecture/layouts.md) using the existing
  document processors and components.
- [Record design references](design-references/) for future experiments.

## Next experiments

Choose one reading task for each experiment. Record a publication name,
edition or link, the design detail worth studying and an original
implementation using synthetic material.

| Candidate | References to explore | Test of the design |
|---|---|---|
| Revision sheet | University formula sheets and field guides | Locate a definition or exception while solving a problem |
| Research report | Statistical bulletins and equity research | Compare a chart with its assumptions and data source |

Try a revision sheet or a research report next. Evaluate how well the
existing document types support it before introducing new semantics.
Keep themes, external plugins and HTML separate from these experiments.
