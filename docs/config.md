# Look and config

## Config file

typeup reads `~/.config/typeup/config.toml`, or `$XDG_CONFIG_HOME/typeup/config.toml`,
or the file named in `$TYPEUP_CONFIG`. Every key is optional:

```toml
mainfont = "Helvetica Neue"   # any font installed on your system
mainfontoptions = []          # fontspec options for it
fontsize = "11pt"
margin = "3cm"
linestretch = 1.25
file_links = true             # false: no absolute paths in PDFs

[legend]                      # see "Legend wording" below
added = "explained by the tutor"
```

The default font is TeX Gyre Heros, a Helvetica-like font that ships
with TeX Live. It is loaded by file name, so it works without installing
fonts system-wide. Maths uses Latin Modern Math.

## Bundled layouts

Use `typeup layouts` to see the available IDs. The config key `layout` sets
the default for notes only. Use `academic/classic` or `academic/margin`
or their aliases `classic` and `d`. An explicit CLI choice wins. Reports
ignore this file, including the default note layout.

## Layout D

Use `--layout d` to try the serif layout on a single note or on a whole
volume. Give the preview its own output path to keep an existing PDF.

```bash
typeup render --layout d note.md -o preview.pdf
typeup combine --layout d notes/ -o volume.pdf
```

The default is `classic`. Set `layout = "d"` above `[legend]` in the
config file to use Layout D by default. A command-line choice wins, so
`--layout classic` always selects the original style. A combined volume
uses one layout throughout.

Layout D uses A4 with a 125 mm text column, an 8 mm gap and a 35 mm
outer margin. It supplies its own fonts, sizes, spacing and margins.
The classic settings `mainfont`, `mainfontoptions`, `fontsize`, `linestretch`
and `margin` apply only to the classic layout. Both styles use the same
links, metadata and legend wording.

The preferred fonts are Libertinus Serif, Libertinus Math and Fira Sans.
The fallbacks are TeX Gyre Pagella, Latin Modern Math and TeX Gyre Heros.
Layout D also uses `fvextra` for line wrapping in code and `ragged2e`
for paragraphs. Both come with standard TeX Live installations.

The layout keeps the original text, including any legend or reading list.
Marks use inline labels. Only theorems, propositions, lemmas and corollaries
get a shaded background. A title like `Theorem 8.15` keeps the supplied
number. See [steps and margin notes](syntax.md#steps-and-margin-notes)
for the optional Markdown conventions.

## Colours and layout

The shared header `src/typeup/data/components/academic/notes-header.tex` defines the base style.
Layout D adds overrides in `src/typeup/data/layouts/academic/margin/header.tex`. The base style covers

- the colours of each box;
- heading styles;
- the gap between paragraphs (`\parskip`);
- the header and footer;
- table stripes;
- the code frame.

Change it there; `typeup path header` prints where the installed copy is.

## Legend wording

Inside the legend, each mark box says what it means. Change the wording
for one note in its front matter, or for all notes in the config file:

```yaml
---
legend-added: explained by the tutor
legend-your: my own notes
---
```

```toml
[legend]
added = "explained by the tutor"
your = "my own notes"
```

The keys are `added`, `your`, `unclear` and `source` (`legend-…` in
front matter). Front matter wins over the config file. In a combined
PDF, a note's front matter changes the wording for that note only.

Values must have the right type (`file_links = false`, not `"false"`;
`mainfontoptions` a list of strings); a wrong one stops typeup with an
error naming the file and key.

Note: pandoc ignores `header-includes` in a note's front matter when a
header file is passed with `--include-in-header`, which typeup does. Put
LaTeX changes in `notes-header.tex` instead.
