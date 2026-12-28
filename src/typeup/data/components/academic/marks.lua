-- typeup: pandoc Lua filter for typed-up study notes (LaTeX output).
-- Use it with the header notes-header.tex; docs/syntax.md has the syntax.
--
-- Marks: where a piece of text came from.
-- A blockquote line that starts with a bold bracket label becomes a box:
--   > **[Added]** text        -> markadded
--   > **[Your mark]** text    -> markyour
--   > **[Unclear]** text      -> markunclear  (also "[Unclear: ...]")
--   > **[Anything else]** text -> marksource{Anything else}
-- Several labelled lines in one blockquote (one paragraph, separated by
-- line breaks) become several boxes, in order. A blockquote without a
-- label stays a normal quote. Inline [text]{.unclear} spans get a red
-- highlight. Other output formats pass through untouched.

if not FORMAT:match("latex") then
  return {}
end

-- Plain text as LaTeX: every special character escaped
local function tex_escape(s)
  return (s:gsub("[\\{}$&#%%_%^~]", function(c)
    if c == "\\" then return "\\textbackslash{}" end
    if c == "^" then return "\\textasciicircum{}" end
    if c == "~" then return "\\textasciitilde{}" end
    return "\\" .. c
  end))
end

local function label_of(inline)
  if inline and inline.t == "Strong" then
    local text = pandoc.utils.stringify(inline)
    return text:match("^%[(.-)%]$")
  end
  return nil
end

local function env_for(label)
  if label == "Added" then return "markadded", nil end
  if label == "Your mark" then return "markyour", nil end
  if label:match("^Unclear") then
    local rest = label:match("^Unclear:%s*(.+)$")
    return "markunclear", rest
  end
  return "marksource", label
end

-- Split a paragraph's inlines into runs, starting a new run at a line break
-- that is followed by a bold [label]
local function split_runs(inlines)
  local runs, current = {}, {}
  local i = 1
  while i <= #inlines do
    local el = inlines[i]
    if (el.t == "SoftBreak" or el.t == "LineBreak") and label_of(inlines[i + 1]) then
      table.insert(runs, current)
      current = {}
    else
      table.insert(current, el)
    end
    i = i + 1
  end
  table.insert(runs, current)
  return runs
end

local function boxed(run)
  local label = label_of(run[1])
  if not label then
    return nil
  end
  local env, extra = env_for(label)
  local body = pandoc.List()
  -- drop the label and the space after it
  local start = 2
  if run[2] and run[2].t == "Space" then start = 3 end
  if extra and env == "markunclear" then
    body:insert(pandoc.Emph(pandoc.Inlines(extra)))
    body:insert(pandoc.Str(":"))
    body:insert(pandoc.Space())
  end
  for k = start, #run do body:insert(run[k]) end
  local open = env == "marksource"
    and ("\\begin{marksource}{" .. tex_escape(extra) .. "}")
    or ("\\begin{" .. env .. "}")
  return { pandoc.RawBlock("latex", open), pandoc.Para(body),
           pandoc.RawBlock("latex", "\\end{" .. env .. "}") }
end

-- A table inside a box: longtable can't break inside a tcolorbox and loses
-- its last rule there, so the table is written as a plain tabular
-- (centred, same rules and stripes), which stays on one page
local function box_table(tbl)
  local tex = pandoc.write(pandoc.Pandoc({ tbl }), "latex")
  local spec = tex:match("\\begin{longtable}%[%]{(.-)}\n")
  if not spec then return tbl end
  local body = tex:match("\\begin{longtable}%[%]{.-}\n(.*)\\end{longtable}")
  -- a repeated header (\endfirsthead ... \endhead) is dropped; the foot
  -- (\endhead ... \endlastfoot) moves to the end
  body = body:gsub("\\endfirsthead\n.-\\endhead\n", "\\endhead\n")
  local head, foot, rows = body:match("^(.-)\\endhead\n(.-)\\endlastfoot\n(.*)$")
  if not head then
    head, rows = body:match("^(.-)\\endhead\n(.*)$")
    foot = ""
  end
  if not head then return tbl end
  -- stripes as outside a box: grey header, then every other row
  return pandoc.RawBlock("latex", "\\par\\smallskip{\\centering\\rowcolors{1}{rowstripe}{}"
    .. "\\renewcommand{\\arraystretch}{1.25}\n\\begin{tabular}{" .. spec .. "}\n"
    .. head .. rows .. foot .. "\\end{tabular}\\par}\\medskip")
end

local function box_tables(blocks)
  local out = pandoc.List()
  for _, b in ipairs(blocks) do
    out:insert(b.t == "Table" and box_table(b) or b)
  end
  return out
end

function BlockQuote(bq)
  local out, plain, changed, box_open = pandoc.List(), pandoc.List(), false, false
  local function flush()
    if #plain > 0 then
      out:insert(pandoc.BlockQuote(plain))
      plain = pandoc.List()
    end
  end
  for _, block in ipairs(bq.content) do
    if (block.t == "Para" or block.t == "Plain") and label_of(block.content[1]) then
      for _, run in ipairs(split_runs(block.content)) do
        local blocks = boxed(run)
        if blocks then
          flush()
          out:extend(blocks)
          changed, box_open = true, true
        elseif #run > 0 then
          plain:insert(pandoc.Para(run))
          box_open = false
        end
      end
    elseif box_open then
      -- whatever follows a labelled line in the same quote (paragraphs,
      -- lists, tables, formulas, code) belongs to that box, up to the next
      -- label: reopen the box's content
      local last_end = out:remove()
      out:insert(block.t == "Table" and box_table(block) or block)
      out:insert(last_end)
    else
      plain:insert(block)
    end
  end
  flush()
  if changed then return out end
  return nil
end

function Span(span)
  if span.classes:includes("unclear") then
    local inlines = pandoc.List({ pandoc.RawInline("latex", "\\unclearinline{") })
    inlines:extend(span.content)
    inlines:insert(pandoc.RawInline("latex", "}"))
    return inlines
  end
end

-- Fenced divs that say what kind of text a block is:
--   ::: definition                      -> Definition 3
--   ::: {.theorem title="Weak duality"} -> Theorem 4 (Weak duality)
--   ::: {.exercise title="Sheet 5, 3c"} -> Exercise 5 (Sheet 5, 3c)
--   ::: proof                           -> Proof. ... (box at the end)
-- The title may hold Markdown and $maths$. Boxes are defined in
-- notes-header.tex; a div with any other class is left alone.
-- ::: legend at the top of a note: "How to read this note", holding one
-- real, shortened example of each mark the note uses; inside it each box
-- title also says what the mark means (notes-header.tex)
local content_boxes = {
  legend = "notelegend",
  definition = "nbdefinition", theorem = "nbtheorem",
  proposition = "nbproposition", lemma = "nblemma",
  corollary = "nbcorollary", example = "nbexample", remark = "nbremark",
  exercise = "nbexercise", proof = "nbproof",
}

-- A box title as LaTeX. A title is inline text: math and emphasis work, but
-- one that starts like a block ("1) Primal" or "(a) ..." as a list,
-- "# ..." as a heading, "> ..." as a quote) must not turn into one. So it
-- is read behind a placeholder word, which keeps pandoc inside a paragraph,
-- and the placeholder is dropped again.
local TITLE_LEAD = "TypeupTitleLead"

local function latex_title(text)
  if not text then return "" end
  -- Not %s: Lua patterns see bytes, and under a UTF-8 locale %s also
  -- matches 0xA0, the second byte of "à", which would cut it in half.
  text = text:gsub("[ \t\r\n]+", " "):gsub("^ ", ""):gsub(" $", "")
  if text == "" then return "" end
  local blocks = pandoc.read(TITLE_LEAD .. " " .. text, "markdown").blocks
  local lead = #blocks == 1 and blocks[1].t == "Para" and blocks[1].content
  if not lead or #lead < 3 or lead[1].t ~= "Str" or lead[1].text ~= TITLE_LEAD
      or lead[2].t ~= "Space" then
    return tex_escape(text) -- not a plain paragraph after all: print it as typed
  end
  local inlines = pandoc.Inlines({})
  for k = 3, #lead do inlines:insert(lead[k]) end
  return (pandoc.write(pandoc.Pandoc({ pandoc.Plain(inlines) }), "latex"):gsub("[ \t\r\n]+$", ""))
end

-- Header metadata: course, label and date (YYYY-MM-DD is written out as
-- "Wed 21 Oct 2026", anything else is printed as given)
local months = { "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug",
                 "Sep", "Oct", "Nov", "Dec" }
local weekdays = { "Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat" }

local month_days = { 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31 }

-- A YYYY-MM-DD date that is not on the calendar (2026-02-30, 2026-13-01)
-- is a typo, so it stops the render instead of printing a wrong header
local function format_date(text)
  local ys, ms, ds = text:match("^(%d%d%d%d)-(%d%d)-(%d%d)$")
  if not ys then return text end
  local y, m, d = tonumber(ys), tonumber(ms), tonumber(ds)
  local leap = (y % 4 == 0 and y % 100 ~= 0) or y % 400 == 0
  local last = (m == 2 and leap) and 29 or month_days[m]
  if not last or d < 1 or d > last then
    error("typeup: " .. text .. " is not a date on the calendar (YYYY-MM-DD)", 0)
  end
  -- Sakamoto's day of the week, 0 = Sunday
  local offsets = { 0, 3, 2, 5, 0, 3, 5, 1, 4, 6, 2, 4 }
  local yy = m < 3 and y - 1 or y
  local wday = (yy + yy // 4 - yy // 100 + yy // 400 + offsets[m] + d) % 7
  return weekdays[wday + 1] .. " " .. d .. " " .. months[m] .. " " .. ys
end

-- A metadata value (or attribute string) as LaTeX: Markdown is rendered,
-- special characters are escaped
local function meta_latex(value, is_date)
  if value == nil then return "" end
  local text
  if type(value) == "string" then
    text = value
  else
    text = pandoc.utils.stringify(value)
  end
  if is_date then text = format_date(text) end
  if text == "" then return "" end
  local doc = pandoc.read(text, "markdown")
  if #doc.blocks == 0 or not doc.blocks[1].content then return "" end
  return (pandoc.write(pandoc.Pandoc({ pandoc.Plain(doc.blocks[1].content) }), "latex"):gsub("[ \t\r\n]+$", ""))
end

function Div(div)
  -- typeup combine opens each note with an empty marker div:
  --   ::: {.typeup-note course="..." label="..." date="YYYY-MM-DD"}
  if div.classes:includes("typeup-note") then
    local a = div.attributes
    return pandoc.RawBlock("latex", "\\notebreak{" .. meta_latex(a.course) .. "}{"
      .. meta_latex(a.label) .. "}{" .. meta_latex(a.date, true) .. "}")
  end
  for _, class in ipairs(div.classes) do
    local env = content_boxes[class]
    if env then
      local open = "\\begin{" .. env .. "}"
      if env ~= "notelegend" then
        open = open .. "{" .. latex_title(div.attributes["title"]) .. "}"
      end
      local out = pandoc.List({ pandoc.RawBlock("latex", open) })
      -- Keep the anchor inside the box so it moves with the box at page
      -- breaks. Let pandoc escape the ID exactly as it does for links.
      if div.identifier ~= "" then
        out:insert(pandoc.Div({}, pandoc.Attr(div.identifier)))
      end
      out:extend(box_tables(div.content))
      out:insert(pandoc.RawBlock("latex", "\\end{" .. env .. "}"))
      return out
    end
  end
end

-- Plain ``` code blocks (no language) get the same frame as highlighted
-- ones, which notes-header.tex draws through pandoc's Shaded environment
function CodeBlock(cb)
  if #cb.classes == 0 then
    return { pandoc.RawBlock("latex", "\\begin{codebox}"), cb,
             pandoc.RawBlock("latex", "\\end{codebox}") }
  end
end

-- The course . lecture . date line goes under the first # heading of each
-- note (a combined PDF holds several notes, each opened by \notebreak)
-- Keep-with-next. A heading, or a short lead-in paragraph ("... is:",
-- "**Corollary 3.6.**", "Rearranging gives") must not end a page while
-- the formula, table, list or box it introduces starts the next one.
-- Before such a block: \needspace (start a new page if fewer than a few
-- lines are left); after a lead-in: \nopagebreak.
local function display_math_only(b)
  if b.t ~= "Para" and b.t ~= "Plain" then return false end
  local seen = false
  for _, el in ipairs(b.content) do
    if el.t == "Math" and el.mathtype == "DisplayMath" then seen = true
    elseif el.t ~= "Space" and el.t ~= "SoftBreak" and el.t ~= "LineBreak" then
      return false
    end
  end
  return seen
end

local function introduces(b)
  if not b then return false end
  if display_math_only(b) then return true end
  if b.t == "Table" or b.t == "BulletList" or b.t == "OrderedList"
     or b.t == "CodeBlock" or b.t == "BlockQuote" or b.t == "Figure"
     or b.t == "DefinitionList" then
    return true
  end
  -- a box opened by this filter (content box, mark box, code box)
  if b.t == "RawBlock" and b.text:match("^\\begin{") ~= nil then return true end
  -- another lead-in line ending in ":" (a chain of lead-ins)
  return (b.t == "Para" or b.t == "Plain")
    and pandoc.utils.stringify(b):match(":%s*$") ~= nil
end

local function is_lead_in(b, nxt)
  if (b.t ~= "Para" and b.t ~= "Plain") or display_math_only(b) then
    return false
  end
  if not introduces(nxt) then return false end
  local text = pandoc.utils.stringify(b)
  if display_math_only(nxt) then return true end  -- text, then its formula
  if text:match(":%s*$") then return true end
  -- a bold label on its own ("Corollary 3.6.") or a short lead-in line
  return utf8.len(text) ~= nil and utf8.len(text) < 80
end

-- One pass over a list of blocks; quotes are handled recursively.
-- Headings and lead-ins that follow each other form one run: only the
-- first gets a \needspace, sized for the whole run plus a few lines of
-- what it introduces (a \needspace inside the run would itself allow a
-- break there).
local function keeper(blocks, i)
  local b = blocks[i]
  if not b then return false end
  if b.t == "Header" then return true end
  return is_lead_in(b, blocks[i + 1])
end

-- extra lines kept free before a table: its rules, head and a first row
-- that may wrap onto two or three lines
local TABLE_ROOM = 5
local variables = PANDOC_WRITER_OPTIONS.variables
local run_in_labels = tostring(variables["typeup-run-in-labels"]) == "true"
local narrow_column = tostring(variables["typeup-narrow-column"]) == "true"

-- Layout D prints the opening label in the first paragraph. Reserving
-- space *after* that label would end the paragraph and strand the label.
local function reserve_space(out, command)
  local pos = #out + 1
  if run_in_labels then
    local i = #out
    if out[i] and out[i].t == "Div" and out[i].identifier ~= "" then i = i - 1 end
    local prev = out[i]
    if prev and prev.t == "RawBlock" and
        (prev.text:match("^\\begin{mark") or prev.text:match("^\\begin{nb")) then
      pos = i
    end
  end
  out:insert(pos, pandoc.RawBlock("latex", command))
end

local function keep_with_next(blocks, top)
  local out, fresh, in_run = pandoc.List(), top, false
  for i, block in ipairs(blocks) do
    local nxt = blocks[i + 1]
    local opens_note = fresh and block.t == "Header" and block.level == 1
    if block.t == "RawBlock" and block.text:match("^\\notebreak") then
      fresh = true
      in_run = false
      out:insert(block)
    elseif keeper(blocks, i) and not opens_note then
      if not in_run then
        local n = 0
        while keeper(blocks, i + n) do n = n + 1 end
        -- Before a table, \Needspace: it measures the space left and
        -- leaves no stretchable break point. With \needspace's soft one,
        -- TeX can still break before the heading after longtable has
        -- started, and longtable then prints its head again at the top of
        -- the next page, above the heading. The extra lines are for the
        -- table's rules, head and first row.
        -- A display directly between the paragraph and a table can cause
        -- the same repeated head when the narrower Layout D column wraps.
        local following = blocks[i + n]
        if narrow_column and following and display_math_only(following) then
          following = blocks[i + n + 1]
        end
        local before_table = following and following.t == "Table"
        local lines = 3 + 3 * n + (before_table and TABLE_ROOM or 0)
        reserve_space(out, (before_table and "\\Needspace{" or "\\needspace{")
          .. lines .. "\\baselineskip}")
      end
      out:insert(block)
      if block.t ~= "Header" then
        out:insert(pandoc.RawBlock("latex", "\\nopagebreak"))
      end
      in_run = keeper(blocks, i + 1)
    else
      in_run = false
      if block.t == "BlockQuote" then
        block.content = keep_with_next(block.content, false)
      end
      out:insert(block)
      if opens_note then
        out:insert(pandoc.RawBlock("latex", "\\notemetaline"))
        fresh = false
      end
    end
  end
  return out
end

function Pandoc(doc)
  doc.blocks = keep_with_next(doc.blocks, true)
  -- a single note: its header from the metadata (typeup fills course,
  -- label and date from the file name unless the note or a flag sets them)
  local m = doc.meta
  -- legend-added / legend-your / legend-unclear / legend-source: what each
  -- mark means, as the legend says it (notes-header.tex has the defaults)
  local roles = { added = "addedrole", your = "yourrole", unclear = "unclearrole",
                  source = "sourcerole" }
  for key, macro in pairs(roles) do
    local value = m["legend-" .. key]
    if value then
      doc.blocks:insert(1, pandoc.RawBlock("latex",
        "\\renewcommand{\\" .. macro .. "}{" .. meta_latex(value) .. "}"))
    end
  end
  if m.course or m.label or m.date then
    doc.blocks:insert(1, pandoc.RawBlock("latex",
      "\\renewcommand{\\notecourse}{" .. meta_latex(m.course) .. "}"
      .. "\\renewcommand{\\notelabel}{" .. meta_latex(m.label) .. "}"
      .. "\\renewcommand{\\notedate}{" .. meta_latex(m.date, true) .. "}"))
  end
  return doc
end

-- Inline code (file paths, function names) may wrap after / _ - . so a
-- long path doesn't run into the right margin
function Code(code)
  local out = {}
  for ch in code.text:gmatch(utf8.charpattern) do
    local t = tex_escape(ch)
    if ch == " " then t = "\\ " end
    if ch == "/" or ch == "_" or ch == "-" or ch == "." then
      t = t .. "\\allowbreak{}"
    end
    out[#out + 1] = t
  end
  return pandoc.RawInline("latex", "\\texttt{" .. table.concat(out) .. "}")
end

-- Short pipe tables get fixed-width columns that never wrap, so one long
-- cell (often a file path) pushes the table off the page. When the widest
-- cells add up to more than about a line, give the columns widths in
-- proportion to their content so they wrap instead.
function Table(tbl)
  -- Widths already set are kept, except the equal ones pandoc derives
  -- from a |---|---| separator when a row is longer than a line
  local first, equal, set = tbl.colspecs[1] and tbl.colspecs[1][2], true, false
  for _, spec in ipairs(tbl.colspecs) do
    if spec[2] and spec[2] ~= 0 then set = true end
    if spec[2] ~= first then equal = false end
  end
  if set and not equal then return nil end
  local n = #tbl.colspecs
  -- maxlen: longest cell per column; maxword: longest piece that can't
  -- wrap (a word, a $formula$, a `path`), so no column gets too narrow
  -- for it
  local maxlen, maxword = {}, {}
  for i = 1, n do maxlen[i] = 3; maxword[i] = 3 end
  local function scan(rows)
    for _, row in ipairs(rows) do
      local col = 1
      for _, cell in ipairs(row.cells) do
        if col <= n then
          local len = utf8.len(pandoc.utils.stringify(cell.contents)) or 0
          -- a file link is already raw LaTeX (Link, below): count its text
          pandoc.walk_block(pandoc.Div(cell.contents), {
            RawInline = function(el)
              local shown = el.text:gsub("\\href%b{}", ""):gsub("\\%a+", ""):gsub("[{}]", "")
              len = len + (utf8.len(shown) or 0)
              for w in shown:gmatch("%S+") do
                maxword[col] = math.max(maxword[col], utf8.len(w) or 0)
              end
            end,
          })
          if len > maxlen[col] then maxlen[col] = len end
          -- an inline formula stays on one line (LaTeX would break it
          -- after "=" in a narrow column)
          cell.contents = pandoc.walk_block(pandoc.Div(cell.contents), {
            Str = function(el) maxword[col] = math.max(maxword[col], utf8.len(el.text) or 0) end,
            Math = function(el)
              if el.mathtype ~= "InlineMath" then return nil end
              maxword[col] = math.max(maxword[col], #el.text)
              return { pandoc.RawInline("latex", "\\mbox{"), el, pandoc.RawInline("latex", "}") }
            end,
          }).content
        end
        col = col + (cell.col_span or 1)
      end
    end
  end
  scan(tbl.head.rows)
  for _, body in ipairs(tbl.bodies) do scan(body.body) end
  local total = 0
  for i = 1, n do total = total + maxlen[i] end
  if total <= 60 then return nil end
  -- about 90 characters fit on a line
  local w, sum = {}, 0
  for i = 1, n do
    w[i] = math.max(0.06, maxlen[i] / total * 0.96, (maxword[i] + 2) / 90)
    sum = sum + w[i]
  end
  for i = 1, n do tbl.colspecs[i][2] = w[i] / sum * 0.96 end
  return tbl
end

-- Links to the course's own files ([the slides](../moodle/slides-05.pdf),
-- written relative to the note): typeup sets TYPEUP_NOTES_DIR to the
-- note's folder and TYPEUP_OUTPUT_DIR to the folder of the PDF it
-- writes, and the link is rewritten so that it opens from that PDF
-- (notes/pdf/, a combined PDF). A link to a PDF becomes a path relative
-- to the output folder; a link to any other file becomes an absolute
-- file:// URL, so the PDF then holds that path. typeup --no-file-links
-- leaves both variables unset and links as written. Web links and
-- #anchors are left alone.
local notes_dir = os.getenv("TYPEUP_NOTES_DIR")
if notes_dir == "" then notes_dir = nil end
local output_dir = os.getenv("TYPEUP_OUTPUT_DIR")
if output_dir == "" then output_dir = nil end

local function split_path(path)
  local parts = {}
  for part in path:gmatch("[^/]+") do table.insert(parts, part) end
  return parts
end

-- Both paths are absolute and hold no "." or "..".
local function relative_to(path, base)
  local target, from = split_path(path), split_path(base)
  local shared = 0
  while shared < #target - 1 and shared < #from and target[shared + 1] == from[shared + 1] do
    shared = shared + 1
  end
  local parts = {}
  for _ = shared + 1, #from do table.insert(parts, "..") end
  for i = shared + 1, #target do table.insert(parts, target[i]) end
  return table.concat(parts, "/")
end

local function file_url(path)
  return "file://" .. path:gsub("[^%w/%-%._~]", function(c)
    return string.format("%%%02X", string.byte(c))
  end)
end

function Link(link)
  local t = link.target
  if not notes_dir or t == "" or t:match("^#") or t:match("^%a[%w+.-]*:") then
    return nil
  end
  -- Split before decoding: %23 is part of the filename, never a fragment.
  -- hyperref accepts a one-based page number and writes a PDF destination.
  local pdf, page = t:match("^([^#]+%.[pP][dD][fF])#page=(.*)$")
  local option = ""
  if pdf then
    -- TeX counters hold signed 32-bit integers.
    local n = page:match("^%d+$") and tonumber(page)
    if not n or n < 1 or n > 2147483647 then
      error("typeup: invalid PDF page in " .. t .. " (use #page=1 or higher)", 0)
    end
    t = pdf
    option = "[page=" .. n .. "]"
  end
  t = t:gsub("%%(%x%x)", function(h) return string.char(tonumber(h, 16)) end)
  local path = t:match("^/") and t or pandoc.path.join({ notes_dir, t })
  local parts = {}
  for part in path:gmatch("[^/]+") do
    if part == ".." then table.remove(parts)
    elseif part ~= "." then table.insert(parts, part) end
  end
  path = "/" .. table.concat(parts, "/")
  -- a PDF: a plain path, which hyperref makes a GoToR link (a %20 there
  -- would not be decoded); anything else: a file:// URL
  local ext = path:match("%.([pP][dD][fF])$")
  if not ext then
    link.target = file_url(path)
    return link
  end
  -- Apple's PDFKit (Preview, Skim) joins an absolute GoToR path onto the
  -- folder of the open PDF and then finds neither the file nor the page.
  -- It resolves a path relative to that folder, as other viewers do.
  if output_dir then path = relative_to(path, output_dir) end
  -- written as raw \href: pandoc would turn spaces into %20 again
  local text = pandoc.write(pandoc.Pandoc({ pandoc.Plain(link.content) }), "latex"):gsub("[ \t\r\n]+$", "")
  local target = path:gsub("[#%%{}\\]", "\\%0")
  local href = "\\href" .. option .. "{" .. target .. "}{" .. text .. "}"
  -- hyperref's PDF extension check is case-sensitive. Limit the override
  -- to this link so that the next one still recognises lowercase .pdf.
  if ext ~= "pdf" then
    href = "{\\hypersetup{extension=" .. ext .. "}" .. href .. "}"
  end
  return pandoc.RawInline("latex", href)
end
