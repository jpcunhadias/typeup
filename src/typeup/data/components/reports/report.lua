-- Leave escaping of user-supplied metadata and span contents to pandoc.
local function tex(s) return pandoc.RawInline("latex", s) end

function Span(span)
  for _, style in ipairs({"positive", "negative"}) do
    if span.classes:includes(style) then
      span.content:insert(1, tex("\\textcolor{" .. style .. "}{"))
      span.content:insert(tex("}"))
      return span.content
    end
  end
end

function Div(div)
  if div.classes:includes("pagebreak") then
    div.content:insert(1, pandoc.RawBlock("latex", "\\clearpage"))
    return div.content
  end
end

function Table(t)
  -- Give short pipe tables the same width as the surrounding text.
  for _, spec in ipairs(t.colspecs) do
    if spec[2] then return end
  end
  local specs = t.colspecs
  for i, spec in ipairs(specs) do
    spec[2] = (i == 1 and 1.6 or 1) / (#specs + 0.6)
  end
  t.colspecs = specs
  return t
end

function Pandoc(doc)
  local m = doc.meta
  local function field(value)
    return pandoc.Inlines(value or {})
  end
  local head = pandoc.Inlines({tex("\\reportmeta{")})
  head:extend(field(m.period))
  head:insert(tex("}{"))
  if m.generated then
    head:insert(tex("Generated~"))
    head:extend(field(m.generated))
  end
  head:insert(tex("}"))
  if m.title then
    head:insert(tex("\\reporttitle{"))
    head:extend(field(m.title))
    head:insert(tex("}{"))
    head:extend(field(m.subtitle))
    head:insert(tex("}"))
  end
  m.title, m.subtitle = nil, nil
  local blocks = pandoc.Blocks({pandoc.Plain(head)})
  local summary = m.summary or {}
  for first = 1, #summary, 4 do
    local count = math.min(4, #summary - first + 1)
    local row = pandoc.Inlines({tex("\\noindent")})
    for i = first, first + count - 1 do
      local item = summary[i]
      if i > first then row:insert(tex("\\hfill")) end
      row:insert(tex("\\reportmetric{" .. count .. "}{"))
      row:extend(field(item.label))
      row:insert(tex("}{"))
      row:extend(field(item.value))
      row:insert(tex("}"))
    end
    blocks:insert(pandoc.Para(row))
  end
  blocks:extend(doc.blocks)
  doc.blocks = blocks
  return doc
end
