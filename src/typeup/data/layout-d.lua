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

-- A short aside and its paragraph occupy one row, as tall as the taller
-- column. No floating or overprinting. Leave complex material in the flow.
local function short_para(b, limit)
  if not b or b.t ~= "Para" then return false end
  if utf8.len(pandoc.utils.stringify(b)) > limit then return false end
  for _, el in ipairs(b.content) do
    if el.t == "Note" or el.t == "Image" or el.t == "LineBreak"
        or el.t == "RawInline" or (el.t == "Math" and el.mathtype == "DisplayMath") then
      return false
    end
  end
  return true
end

function Pandoc(doc)
  if not FORMAT:match("latex") then return end
  steps(doc.blocks)
  local out, i = pandoc.Blocks({}), 1
  while i <= #doc.blocks do
    local b, next_block = doc.blocks[i], doc.blocks[i + 1]
    if b.t == "Div" and b.identifier == "" and #b.content == 1
        and (b.classes:includes("aside") or b.classes:includes("question"))
        and short_para(b.content[1], 160) and short_para(next_block, 600) then
      local color = b.classes:includes("question") and "noterust" or "addedframe"
      local row = pandoc.Inlines({pandoc.RawInline("latex", "\\begin{notepair}")})
      row:extend(next_block.content)
      row:insert(pandoc.RawInline("latex", "\\noteside{" .. color .. "}"))
      local side = b.content[1].content
      if #side > 2 and side[1].t == "Strong" and side[2].t == "SoftBreak" then
        side[2] = pandoc.RawInline("latex", "\\par\\smallskip\\color{metacol}")
      end
      row:extend(side)
      row:insert(pandoc.RawInline("latex", "\\end{notepair}"))
      out:insert(pandoc.Para(row))
      i = i + 1
    else
      out:insert(b)
    end
    i = i + 1
  end
  doc.blocks = out
  return doc
end
