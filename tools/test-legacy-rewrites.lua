-- Run from the repository root with: texlua tools/test-legacy-rewrites.lua
--
-- Each tools/testfiles/legacy-rewrites/NAME.tex is rewritten by
-- legacy-osglecture-rewrites.lua; the result must equal NAME.expected.
-- NAME.report, if present, lists one manual-candidate topic per line that
-- the report must name.  NAME.rules.lua, if present, is passed as
-- --project-rules.  After a deliberate change of the tool, regenerate an
-- expectation with
--   texlua tools/legacy-osglecture-rewrites.lua --quiet NAME.tex NAME.expected
-- (remove the old NAME.expected first) and review the difference.
--
-- A project tests its own rules with the same runner:
--   texlua <osglecture>/tools/test-legacy-rewrites.lua \
--     --fixtures=DIR --project-rules=FILE
-- runs every fixture in DIR with FILE as project rules.
local here = arg[0]:match("^(.*)/[^/]*$") or "."
local tool = here .. "/legacy-osglecture-rewrites.lua"
local dir = here .. "/testfiles/legacy-rewrites"
local common_rules
for _, a in ipairs(arg) do
  if a:match("^%-%-fixtures=") then dir = a:sub(12)
  elseif a:match("^%-%-project%-rules=") then common_rules = a:sub(17)
  else io.stderr:write("unknown argument: " .. a .. "\n"); os.exit(2) end
end

local function read(path)
  local file = io.open(path, "rb")
  if not file then return nil end
  local result = file:read("a")
  file:close()
  return result
end

local names = {}
for entry in lfs.dir(dir) do
  local name = entry:match("^(.+)%.tex$")
  if name then names[#names + 1] = name end
end
table.sort(names)
assert(#names > 0, "no fixtures in " .. dir)

local failures = 0
for _, name in ipairs(names) do
  local output, log = os.tmpname(), os.tmpname()
  os.remove(output)
  local rules = ""
  if common_rules then rules = rules .. ' "--project-rules=' .. common_rules .. '"' end
  if read(dir .. "/" .. name .. ".rules.lua") then
    rules = rules .. ' "--project-rules=' .. dir .. "/" .. name .. '.rules.lua"'
  end
  local ok = os.execute('texlua "' .. tool .. '"' .. rules .. ' "' .. dir .. "/" .. name
    .. '.tex" "' .. output .. '" 2>' .. log)
  local result, report = read(output), read(log) or ""
  os.remove(output); os.remove(log)
  local problems = {}
  if not ok or not result then
    problems[#problems + 1] = "the tool failed:\n" .. report
  elseif result ~= read(dir .. "/" .. name .. ".expected") then
    problems[#problems + 1] = "output differs from " .. name .. ".expected"
  end
  for topic in (read(dir .. "/" .. name .. ".report") or ""):gmatch("[^\n]+") do
    if not report:find(topic, 1, true) then
      problems[#problems + 1] = "report does not name: " .. topic
    end
  end
  if #problems > 0 then
    failures = failures + 1
    print("FAIL " .. name)
    for _, problem in ipairs(problems) do print("  " .. problem) end
  else
    print("ok   " .. name)
  end
end
if failures > 0 then os.exit(1) end
