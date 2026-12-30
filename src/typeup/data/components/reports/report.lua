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

-- Front matter text arrives as inlines. An unquoted true or a nested list
-- has no printed form, so name the field instead of failing inside pandoc.
local function field(name, value)
  if value == nil then return pandoc.Inlines({}) end
  local kind = pandoc.utils.type(value)
  if kind ~= "Inlines" and kind ~= "string" then
    error("typeup: report field '" .. name .. "' must be text. Quote the value", 0)
  end
  return pandoc.Inlines(value)
end

function Pandoc(doc)
  local m = doc.meta
  local head = pandoc.Inlines({tex("\\reportmeta{")})
  head:extend(field("period", m.period))
  head:insert(tex("}{"))
  if m.generated ~= nil then
    head:insert(tex("Generated~"))
    head:extend(field("generated", m.generated))
  end
  head:insert(tex("}"))
  if m.title ~= nil then
    local title = field("title", m.title)
    head:insert(tex("\\reporttitle{"))
    head:extend(title)
    head:insert(tex("}{"))
    head:extend(field("subtitle", m.subtitle))
    head:insert(tex("}"))
    -- pandoc takes the PDF's title from the one cleared below.
    m["title-meta"] = m["title-meta"] or pandoc.utils.stringify(title)
  end
  m.title, m.subtitle = nil, nil
  local blocks = pandoc.Blocks({pandoc.Plain(head)})
  local summary = m.summary or pandoc.List({})
  if pandoc.utils.type(summary) ~= "List" then
    error("typeup: report field 'summary' must be a list of label and value pairs", 0)
  end
  for first = 1, #summary, 4 do
    local count = math.min(4, #summary - first + 1)
    local row = pandoc.Inlines({tex("\\noindent")})
    for i = first, first + count - 1 do
      local item = summary[i]
      if pandoc.utils.type(item) ~= "table" then
        error("typeup: report field 'summary' must be a list of label and value pairs", 0)
      end
      if i > first then row:insert(tex("\\hfill")) end
      row:insert(tex("\\reportmetric{" .. count .. "}{"))
      row:extend(field("summary label", item.label))
      row:insert(tex("}{"))
      row:extend(field("summary value", item.value))
      row:insert(tex("}"))
    end
    blocks:insert(pandoc.Para(row))
  end
  blocks:extend(doc.blocks)
  doc.blocks = blocks
  return doc
end
