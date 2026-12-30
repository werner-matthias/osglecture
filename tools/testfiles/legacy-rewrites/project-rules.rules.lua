-- Example project rules for the fixture project-rules.tex: one command, one
-- environment with a verbatim body, report entries, an overlay-aware
-- command and a file-wide check.
return {
  verbatim = { "shellsession" },
  setup = function(api)
    api.H.oldbox = function(s, i, base)
      local args, e = api.parse(s, i, "m")
      if not args then return nil end
      api.count("\\oldbox -> \\fbox")
      return "\\fbox{" .. api.rewrite(args[1], base + i) .. "}", e
    end
    api.E.shellsession = function(s, i, base, env)
      local bs, be, after = api.env_body(s, i, env)
      if not bs then return nil end
      api.count("shellsession -> ansiterm")
      return "\\begin{ansiterm}[]" .. s:sub(bs, be) .. "\\end{ansiterm}"
        .. api.own_line(s, after), after
    end
    api.VERB_BEGIN.shellsession = true
    api.REPORT_ONLY.projectindex = { "\\projectindex", "project macro; keep it" }
    api.REPORT_ENV.projectbox = "project box; declare it in the project setup"
    api.STYLED.projectmark = "m"
    for pos in api.text:gmatch("()OLD%-PATH") do
      api.note(pos, "OLD-PATH", "file-wide check of the project")
    end
  end,
}
