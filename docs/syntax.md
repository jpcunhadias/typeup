# Note syntax

A note is ordinary pandoc Markdown with maths in `$…$` and `$$…$$`.
typeup adds a few conventions on top of it.

## Marks: where a line came from

A blockquote line that starts with a bold label in brackets becomes a
coloured box:

```markdown
> **[Added]** The missing step: subtract $x$ from both sides.
> **[Your mark]** "check" written next to the name.
> **[Unclear: page 4, line 2]** Reads as $a_{ij}x_i$ or $a_{ij}x_j$.
> **[From the board, photo 21]** Any other label names a source.
```

| Label | Box | Meant for |
|---|---|---|
| `[Added]` | blue | what the typist added: a missing step, an explanation, a book reference |
| `[Your mark]` | amber | the writer's own margin notes, question marks, arrows |
| `[Unclear]`, `[Unclear: where]` | red | a reading that is a guess; the part after `:` says where in the original |
| `[anything else]` | grey | content from the source the label names |

- Several labelled lines in one blockquote become several boxes, in order.
- Everything that follows a labelled line in the same blockquote
  (paragraphs, lists, tables, formulas, code) belongs to that box, up to
  the next label. Leave a `>` line empty before a list or table.
- A table inside a box stays on one page (it can't break across pages
  there); keep long tables outside boxes.
- A blockquote without a label stays an ordinary quote.

For a single uncertain symbol in running text, use an inline span:
`the pivot is [$x_2$?]{.unclear}`.

## Content boxes: what kind of text it is

```markdown
::: {.definition title="Dual problem"}
…
:::

::: {.theorem title="Weak duality"}
…
:::

::: proof
…
:::
```

Classes: `definition`, `theorem`, `proposition`, `lemma`, `corollary`,
`example`, `remark`, `exercise` and `proof`.

- All of them except `proof` share one counter (Definition 1, Example 2,
  Theorem 3), which restarts with each note in a combined PDF.
- `title` is optional and may contain `$maths$`.
- `proof` is unnumbered and ends with a box (□).
- Marks work inside content boxes.
- A div with any other class is left alone.

### Linking a statement to its proof

Give each box a unique ID within the note. For example, put the statement
in the lecture and the proof in an appendix.

```markdown
::: {#duality .theorem title="Weak duality"}
Every feasible dual value bounds the primal optimum. [Proof](#dual-proof)
:::

## Appendix

::: {#dual-proof .proof}
… [Back to the theorem](#duality)
:::
```

You can reuse both IDs in a different note. `typeup combine` keeps each
pair of links within its own note.

## Steps and margin notes

In [Layout D](config.md#layout-d), add `{.step}` to a heading to number
a procedure. The sequence restarts at each level-one heading and at the
start of each note. Other headings retain their own wording and numbering.

Put a short `aside` or `question` immediately before the paragraph it
belongs to. A bold first line makes an optional label. Keep the next line
in the same paragraph.

```markdown
## Find the candidates {.step}

::: question
**My question**
Does a zero slope guarantee a minimum?
:::

::: aside
[Lecture 3, p. 5](slides.pdf#page=5)
:::

A zero slope only identifies a candidate. For $g(t)=t^3$, the slope
vanishes at zero and the function keeps increasing through it.
```

Group annotations for one paragraph directly above it. Layout D gives
the last eligible question priority over a general aside. Earlier questions
and other comments stay in the text. An `aside` containing just a link
counts as a citation. These citations appear in order below the question
or on their own if the margin is empty.

The renderer measures the margin content before placing it. It allows
about five lines (65 pt) beside one paragraph. If the references do not fit,
they move together to a compact line above the paragraph. A question
that is too tall stays in the text. Each pair takes the height of its
taller column and moves together at a page break.

Use a single short paragraph in each column. Each candidate margin note
can contain up to 160 characters beside a paragraph of up to 600. Words
and formulas over 16 characters, footnotes, explicit IDs and complex
blocks stay in the text. Use short link labels even for long filenames.
Classic renders the paragraphs in source order. Existing blockquote
marks stay in the text in either layout.

## The legend

A `::: legend` div draws a "How to read this note" frame. Put one short,
real example of each mark the note uses in it. Inside the legend, each box
title is followed by what the mark means:

```markdown
::: legend
> **[Added]** A linear combination is a weighted sum …
> **[Unclear: page 3, line 4]** Reads as $c_1 = 2$ or $c_1 = 3$.

Plain text is what was written in the lecture, tidied.
:::
```

To change those explanations, see [config.md](config.md#legend-wording).

## Page breaks

The filter keeps a heading, or a short lead-in line (one ending in ":", a
bold label, or under about 80 characters), on the same page as the
formula, list, table, code block or box it introduces. It can't see one
case: a lead-in that is the last line *inside* a box while what it
introduces comes after the box. Keep both inside the box, or both outside.

## Tables, code and long lines

- Pipe tables whose content adds up to more than about one line get
  column widths in proportion to their content, so cells wrap instead of
  running off the page. Table rows are striped.
- Inline `code` may break after `/ _ - .`, so long paths wrap.
- Code blocks get a light frame, with or without a language.
- A display equation longer than about 90 characters of LaTeX does not
  wrap. Split it with `aligned`.
- "Missing character" warnings mean the font lacks a symbol. Write it as
  maths instead (`$\to$` instead of →).

## Links to files

A link to a local file, written relative to the note
(`[the slides](../slides/week1.pdf)`), is rewritten so that it opens from
the PDF typeup writes (`pdf/`, a combined PDF). A link to a PDF becomes a
path relative to the folder of that output. A link to any other file
becomes an absolute `file://` link.

To open a specific page, append `#page=N` to a local PDF link. Count from
1 at the first page of the file, including the cover. The visible citation
can use the printed page number. For example, if printed page 10 is the
twelfth page of the PDF, write

```markdown
[Week 1, p. 10](<../slides/Week one.pdf#page=12>)
```

The angle brackets allow spaces in the filename. The PDF viewer must
support links to pages in other PDFs. Typeup checks the number format
but does not open the source file to check its length.

A link to a PDF opens while the output stays in the folder it was rendered
into. Render again after moving it. On macOS, Skim follows these links.
Preview may refuse to open a second file. Both read accented letters in
the name of a linked PDF wrongly, so keep those names in plain ASCII.

Absolute links include the local path, which can contain your user name.
Use `--no-file-links` (or `file_links = false` in the
[config](config.md)) for PDFs you share: the links then stay as written.
Web links and `#anchors` are never changed.
