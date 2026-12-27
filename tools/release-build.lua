-- Generate a release build configuration from a module and portable settings.
return function(source, shared, bundled, module_name, bundle_modules)
  local members = {}
  for _, name in ipairs(bundle_modules) do members[name] = true end
  local count
  source, count = source:gsub('maindir%s*=%s*["\']%.%./?["\']',
    bundled and 'maindir = ".."' or 'maindir = "."', 1)
  if count ~= 1 then error("cannot locate module maindir in build.lua") end
  for _, field in ipairs({ "checkdeps", "typesetdeps" }) do
    source = source:gsub("(" .. field .. "%s*=%s*{)(.-)(})",
      function(opening, entries, closing)
        local kept = { }
        for quote, dep in entries:gmatch('(["\'])(.-)%1') do
          local name = dep:match("^%.%./([^/]+)$")
          if not dep:match("^%.%./") or (bundled and members[name]) then
            table.insert(kept, string.format("%q", dep))
          end
        end
        return opening .. table.concat(kept, ", ") .. closing
      end)
  end
  local prefix = ""
  if bundled then
    local entries = { }
    for _, name in ipairs(bundle_modules) do
      table.insert(entries, "[" .. string.format("%q", name) .. "] = true")
    end
    prefix = "portable_bundle_members = { " .. table.concat(entries, ", ") .. " }\n"
  end
  local replacement = prefix .. 'portable_release = true\n' .. shared
  if bundled and module_name == "osglecture" then
    replacement = replacement .. '\ntextfiledir = ".."\n'
  end
  source, count = source:gsub('dofile%s*%(%s*["\']%.%./build%.lua["\']%s*%)',
    function() return replacement end, 1)
  if count ~= 1 then error("cannot locate shared build.lua in module build.lua") end
  return source
end
