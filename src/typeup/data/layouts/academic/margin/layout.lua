-- Optional Layout D pass, between combine.lua and marks.lua.
-- Only explicitly marked steps get numbers. Keep the original heading ID.
local function steps(blocks)
  local n = 0
  for _, b in ipairs(blocks) do
    if b.t == "Div" and b.classes:includes("typeup-note") then n = 0 end
    if b.t == "Header" then
      if b.level == 1 then n = 0 end
      if b.classes:includes("step") then
        n = n + 1
        b.content:insert(1, pandoc.RawInline("latex", string.format("\\notestep{%02d}", n)))
      end
    end
  end
end

-- Keep complex paragraphs in the normal flow. Check inside emphasis and
-- links too: a short link target says nothing about the printed label.
local function short_para(b, margin)
  if not b or b.t ~= "Para" then return false end
  local text = pandoc.utils.stringify(b)
  if utf8.len(text) > (margin and 160 or 600) then return false end
  if margin then
    for word in text:gmatch("[^ \t\r\n]+") do
      if utf8.len(word) > 16 then return false end
    end
  end
  local safe = true
  b:walk({Inline = function(el)
    if el.t == "Note" or el.t == "Image" or el.t == "LineBreak"
        or el.t == "RawInline" or (el.t == "Math" and el.mathtype == "DisplayMath")
        or (margin and el.t == "Math" and utf8.len(el.text) > 16)
        or (el.identifier and el.identifier ~= "") then
      safe = false
    end
  end})
  return safe
end

local function annotation(b)
  return b and b.t == "Div" and b.identifier == "" and #b.content == 1
    and (b.classes:includes("aside") or b.classes:includes("question"))
    and b.content[1].t == "Para"
end

local function tex(s) return pandoc.RawInline("latex", s) end

-- One paragraph gets one margin slot. Prefer a question, and collect
-- link-only asides in source order. Never discard the other paragraphs.
local function place(blocks, first, body, out)
  local chosen, links = nil, pandoc.Inlines({})
  local cited = {}
  for i = first, body - 1 do
    local b = blocks[i]
    local para = b.content[1]
    if short_para(para, true) then
      if b.classes:includes("question") then
        chosen = i  -- Earlier questions stay in order above the answer.
      elseif #para.content == 1 and para.content[1].t == "Link" then
        if #links > 0 then links:insert(tex("\\notecitebreak{}")) end
        links:insert(para.content[1])
        cited[i] = true
      elseif not chosen then
        chosen = i
      end
    end
  end
  for i = first, body - 1 do
    if i ~= chosen and not cited[i] then out:insert(blocks[i]) end
  end
  if not chosen and #links == 0 then
    out:insert(blocks[body])
    return
  end

  local side, color = pandoc.Inlines({}), "addedframe"
  if chosen then
    if blocks[chosen].classes:includes("question") then color = "noterust" end
    side = blocks[chosen].content[1].content
    if #side > 2 and side[1].t == "Strong" and side[2].t == "SoftBreak" then
      side[2] = tex("\\notelabelbreak{}")
    end
  end
  local row = pandoc.Inlines({tex("\\begin{notepair}\\noteside{" .. color .. "}{")})
  row:extend(side)
  row:insert(tex("}{"))
  row:extend(links)
  row:insert(tex("}"))
  row:extend(blocks[body].content)
  row:insert(tex("\\end{notepair}"))
  out:insert(pandoc.Para(row))
end

function Pandoc(doc)
  if not FORMAT:match("latex") then return end
  steps(doc.blocks)
  local out, i = pandoc.Blocks({}), 1
  while i <= #doc.blocks do
    local first = i
    while annotation(doc.blocks[i]) do i = i + 1 end
    if i > first and short_para(doc.blocks[i], false) then
      place(doc.blocks, first, i, out)
    else
      for j = first, math.min(i, #doc.blocks) do out:insert(doc.blocks[j]) end
    end
    i = i + 1
  end
  doc.blocks = out
  return doc
end
