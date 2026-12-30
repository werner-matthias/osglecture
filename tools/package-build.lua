-- Shared package build settings. This file is also embedded in release builds.
textfiles = textfiles or { "README.md" }
unpackfiles = unpackfiles or { "*.dtx" }
sourcefiles = sourcefiles or { "*.dtx" }
typesetfiles = typesetfiles or (
  type(module) == "string" and module ~= "" and { module .. ".dtx" } or { "*.dtx" }
)
stdengine = "luatex"
checkengines = { "luatex" }
tdsroot = tdsroot or "lualatex"
typesetexe = "lualatex"
typesetopts = "-interaction=nonstopmode -shell-escape --synctex=10"
maxruns = 3

function normalize_tagname(tagname)
  if not tagname:match("^v") then return "v" .. tagname end
  return tagname
end

-- Release archives use installed dependencies; sibling paths are only valid
-- for members actually shipped inside the same release bundle.
if portable_release then
  local function available(deps)
    local result = {}
    for _, dep in ipairs(deps or {}) do
      local sibling = dep:match("^%.%./([^/]+)$")
      if not dep:match("^%.%./") or (sibling and portable_bundle_members
          and portable_bundle_members[sibling] and fileexists(dep .. "/build.lua")) then
        table.insert(result, dep)
      end
    end
    return result
  end
  checkdeps = available(checkdeps)
  typesetdeps = available(typesetdeps)
  docfiledir = "."
  local target = options["target"]
  if target == "ctan" or target == "bundlectan" or target == "install" then
    docfiles = docfiles or {}
    table.insert(docfiles, module .. "-en.pdf")
    table.insert(docfiles, module .. "-de.pdf")
  end
  local standard_install_files = install_files
  function install_files(targetdir, full, dry_run)
    local errorlevel = standard_install_files(targetdir, full, dry_run)
    if errorlevel ~= 0 or not full or dry_run then return errorlevel end
    local docdir = targetdir .. "/doc/" .. moduledir
    mkdir(docdir)
    for _, pattern in ipairs(textfiles) do
      for _, name in ipairs(filelist(textfiledir, pattern)) do
        errorlevel = errorlevel + cp(name, textfiledir, docdir)
      end
    end
    return errorlevel
  end
end

bilingualfiles = bilingualfiles or { }

function typeset(file, dir, cmd)
   dir = dir or "."
   local jobnames
   local ext = file:match("%.([^.]*)$")
   local stem = file:match("([^/]+)%.[^.]*$")
   local bilingual = false
   for _, name in ipairs(bilingualfiles) do
      if name == file:match("([^/]+)$") then
         bilingual = true
      end
   end
   print(" typeset called")
   if ext == 'dtx' then 
      jobnames = {module.."-en", module.."-de"}
   elseif bilingual then
      jobnames = {stem.."-en", stem.."-de"}
   else
      jobnames = {stem}
   end
   for _, job in ipairs(jobnames) do
      local errorlevel
      
      for i = 1, typesetruns do
	 errorlevel = tex(file, dir, cmd .. " -jobname=" .. job)
	 if errorlevel ~= 0 then return errorlevel end
	 
	 if i == 1 then
	    makeindex(job, dir, ".idx", ".ind", ".ilg", indexstyle)
	 end
	 
	 if i > 1 and not rerun_needed(job, dir) then
	    break
	 end
      end
      --[[ Actually, doc() is responsible to save the results.
	         However, it can't cope with changed file stems.
      --]]
      cp(job..".pdf", typesetdir, docfiledir)
   end
   
  return 0
end

function rerun_needed(job, dir)
  local log = io.open(dir .. "/" .. job .. ".log", "r")
  if not log then return false end
  local s = log:read("*all")
  log:close()

  return
    s:find("Rerun to get cross%-references right") or
    s:find("Label%(s%) may have changed") or
    s:find("There were undefined references") or
    s:find("Rerun LaTeX")
end


-- Version updates for a package's documented source and Lua files.
local function update_lua_tag(content, tagname, tagdate)
  local updated = content:gsub(
    "(Date:%s*\n%s*)%d%d%d%d%-%d%d%-%d%d",
    "%1" .. tagdate
  )
  updated = updated:gsub(
    "(Version:%s*\n%s*)v?[%w%.%-]+",
    "%1" .. tagname
  )
  return updated
end


function update_package_tag(file, content, tagname, tagdate)
  local iso_date = tagdate:gsub("/", "-")
  tagname = normalize_tagname(tagname)

  if file:match("%.lua$") then
    return update_lua_tag(content, tagname, iso_date)
  end

  if file:match("%.dtx$") then
    local updated = content:gsub(
      "(\\ProvidesExpl%a*%s*{[^}]+}%s*\n?%s*{)"
        .. "%d%d%d%d[/-]%d%d[/-]%d%d"
        .. "(}%s*%s*{)[^}%s]+(})",
      "%1" .. iso_date .. "%2" .. tagname .. "%3"
    )

--[[
  Lua has no \Provides... declaration. Restrict its independent metadata
  update to the docstrip guard so that no other embedded file becomes a
  second source for the package version.
  NOTE: Has to be adapted in case of several lua files.
]]
    updated = updated:gsub(
      "(%%<%*lua>\n)(.-)(\n%%</lua>)",
      function(opening, lua, closing)
        return opening .. update_lua_tag(lua, tagname, iso_date) .. closing
      end,
      1
    )
    return updated
  end

  return content
end

if portable_release then
  update_tag = update_package_tag
end
