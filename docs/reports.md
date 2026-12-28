# Reports

[Compare the analytical and executive layouts](gallery/#reports).
Both use the same source. The executive layout gives figures a shaded
background and numbers second-level headings. It preserves all content,
including explicit page breaks, and can run to additional pages.

```sh
typeup render report.md --layout reports/analytical -o analytical.pdf
typeup render report.md --layout reports/executive -o executive.pdf
```

Run `typeup render examples/report/report.md --document report -o sample.pdf`
from a checkout to try the [fictional example](../examples/report/report.md).
The [chart script](../examples/report/chart.py) is optional. Its vector PDF
is included, so rendering requires only the normal Typeup dependencies.

Reports use A4, TeX Gyre Heros and a separate filter and header. Note
settings, file name metadata, marks and numbering do not apply. The layout ID selects the document type.

```markdown
---
title: Service performance
subtitle: Support desk
period: Q4 2026
generated: '2027-01-03'
summary:
  - label: Requests
    value: '480'
  - label: Resolved
    value: '475'
---

## Response time

The median response time [improved by 12%]{.positive}.

::: pagebreak
:::

# Detail

| Team | Requests | Resolved |
|:-----|---------:|---------:|
| East | 200 | 198 |
| West | 280 | 277 |
```

All fields are optional. Quote dates and formatted numbers. The period and
generation date repeat above each page. The title and page count appear
below. Summary figures run four to a row. Use short labels and values.

Use `[text]{.positive}` and `[text]{.negative}` for coloured text and include
the meaning in words. Pipe tables use the column alignment in Markdown.
Long tables repeat their headers. Use `![](chart.pdf){width=100%}` for an
inline chart relative to the Markdown file. Missing assets fail the render.
Use an empty `pagebreak` div to start a new page.

For plain pandoc, use `typeup path report-filter` and
`typeup path report-header` with `--lua-filter` and `--include-in-header`,
plus `--pdf-engine=xelatex -V fontsize:11pt`.
