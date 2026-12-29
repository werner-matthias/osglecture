--[[
  Package: semcat
  Date:
  2026-08-31
  Version:
  v0.2.0
]]
--<*lua>
local M = {}

-- Percent-encodes everything outside the URL-safe unreserved set
-- (RFC 3986), so a QR redirect target survives arbitrary document ids
-- and jobnames without the caller having to sanitize them by hand.
function M.urlencode(str)
  str = str:gsub(
    "([^%w%-%_%.%~])",
    function(c) return string.format("%%%02X", string.byte(c)) end
  )
  return str
end

-- Draws a continuous, page-break-safe margin bar for a block-level
-- marking in two steps:
--
-- 1. While a marking is active, post_linebreak_filter tags every line of
--    every paragraph with the attribute "semcat_bar": the id of the
--    active bar, or 0 outside any marking. Lines are marked explicitly
--    rather than through the current attribute state, so boxes the
--    output routine builds while a marking is open (page body, header)
--    never inherit it.
-- 2. pre_shipout_filter walks the finished page. In every vertical list
--    it collects runs of consecutive lines with the same bar id and draws
--    one rule per run, from the top of the first to the bottom of the
--    last line, using the glue as finally set. Interline glue, \parskip,
--    list and display skips are therefore covered; the bar sits at the
--    left edge of the list, independent of list indentation. Boxes
--    without the attribute (display math, minipages, tcolorboxes) between
--    two lines of the same run belong to the run; a line marked 0 ends
--    it. A run that crosses a page break simply yields one bar per page.
M.bar_gap = tex.sp("2pt")

local bar_attr = luatexbase.new_attribute("semcat_bar")
local hlist_id = node.id("hlist")
local vlist_id = node.id("vlist")
local rule_id = node.id("rule")
local glue_id = node.id("glue")
local kern_id = node.id("kern")

local bars = {}       -- id -> template node list (colored, artifact rule)
local active_id = nil

function M.bar_begin(boxnum)
  bars[#bars + 1] = node.copy_list(tex.box[boxnum].list)
  active_id = #bars
end

function M.bar_end()
  active_id = nil
end

luatexbase.add_to_callback("post_linebreak_filter", function(head)
  -- Footnote text (see \l__semcat_bar_suspend_int in semcat.dtx) is never
  -- part of a marking.
  local value = active_id or 0
  if tex.count["l__semcat_bar_suspend_int"] ~= 0 then value = 0 end
  for n in node.traverse_id(hlist_id, head) do
    node.set_attribute(n, bar_attr, value)
  end
  return true
end, "semcat.bar")

-- Builds a zero-size hlist whose rule hangs down by "extent" from the
-- box's own baseline and sits "gap" to the left of the list edge.
local function make_bar(id, extent)
  local list = node.copy_list(bars[id])
  local width = 0
  for n in node.traverse(list) do
    if n.id == rule_id then
      n.height = 0
      n.depth = extent
      width = n.width
    end
  end
  local lead = node.new(kern_id)
  lead.subtype = 1
  lead.kern = -(width + M.bar_gap)
  local trail = node.new(kern_id)
  trail.subtype = 1
  trail.kern = M.bar_gap
  lead.next = list
  list.prev = lead
  local tail = node.tail(list)
  tail.next = trail
  trail.prev = tail
  local box = node.new(hlist_id)
  box.list = lead
  box.width, box.height, box.depth = 0, 0, 0
  box.dir = "TLT"
  return box
end

local process_box

local function process_vlist(vlist)
  local y = 0
  local run = nil        -- { id, first, top, bottom }
  local pending = {}     -- unmarked boxes after the current run's last line
  local runs = {}
  local function close()
    if run then runs[#runs + 1] = run end
    for _, box in ipairs(pending) do process_box(box) end
    run, pending = nil, {}
  end
  local n = vlist.list
  while n do
    local id = n.id
    if id == hlist_id or id == vlist_id or id == rule_id then
      local top = y
      y = y + n.height + n.depth
      local mark = (id ~= rule_id) and node.has_attribute(n, bar_attr) or nil
      if mark and mark > 0 then
        if run and run.id == mark then
          run.bottom = y
          pending = {}
        else
          close()
          run = { id = mark, first = n, top = top, bottom = y }
        end
      elseif mark == 0 then
        close()
      elseif run then
        pending[#pending + 1] = n
      elseif id ~= rule_id then
        process_box(n)
      end
    elseif id == glue_id then
      y = y + node.effective_glue(n, vlist)
    elseif id == kern_id then
      y = y + n.kern
    end
    n = n.next
  end
  close()
  for _, r in ipairs(runs) do
    if bars[r.id] then
      vlist.list = node.insert_before(vlist.list, r.first,
        make_bar(r.id, r.bottom - r.top))
    end
  end
end

process_box = function(box)
  if box.id == vlist_id then
    process_vlist(box)
  elseif box.id == hlist_id then
    for n in node.traverse(box.list) do
      if n.id == hlist_id or n.id == vlist_id then process_box(n) end
    end
  end
end

luatexbase.add_to_callback("pre_shipout_filter", function(head)
  if #bars > 0 then process_box(head) end
  return true
end, "semcat.bar")
-- Bars must exist before luacolor turns color attributes into PDF
-- literals and before tagpdf marks content.
if luatexbase.declare_callback_rule then
  luatexbase.declare_callback_rule("pre_shipout_filter",
    "semcat.bar", "before", "luacolor.process")
  luatexbase.declare_callback_rule("pre_shipout_filter",
    "semcat.bar", "before", "tagpdf/mc")
end

return M
--</lua>
