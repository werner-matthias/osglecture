-- Run from the repository root with: texlua tools/test-release-build.lua
local render = dofile("tools/release-build.lua")
local modules = dofile("tools/packages.lua").modules
local members = { "osglecture", "osgdocmk", "manual-src" }

local function read(path)
  local file = assert(io.open(path, "rb"))
  local result = file:read("*a")
  file:close()
  return result
end

local portable = read("tools/package-build.lua")
local function test(name, bundled, module_name)
  local generated = render(read(name .. "/build.lua"), portable,
    bundled, module_name or name, members)
  assert(load(generated, "@" .. name .. "/build.lua"))
  assert(not generated:find('dofile("../build.lua")', 1, true), name)
  assert(not generated:find("collection-build.lua", 1, true), name)
  assert(generated:find('portable_release = true', 1, true), name)
  if not bundled then
    assert(generated:find('maindir = "."', 1, true), name)
    for field in ("checkdeps typesetdeps"):gmatch("%S+") do
      for dependencies in generated:gmatch(field .. "%s*=%s*{(.-)}") do
        assert(not dependencies:find("../", 1, true), name .. ": " .. field)
      end
    end
  end
end

for _, entry in ipairs(modules) do
  test(entry.name, entry.bundle ~= nil)
end
test("manual-src", true, "osglecture-manual")

local synthetic = [[
maindir = ".."
checkdeps = { "../osgmodes", "../osglecture", "external" }
dofile("../build.lua")
]]
local bundled = render(synthetic, portable, true, "sample", members)
assert(bundled:match('checkdeps%s*=%s*{[^}]*"%.%./osglecture"'))
assert(bundled:match('checkdeps%s*=%s*{[^}]*"external"'))
assert(not bundled:match('checkdeps%s*=%s*{[^}]*"%.%./osgmodes"'))
print("Release build configurations: OK")
