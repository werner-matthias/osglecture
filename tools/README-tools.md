= Helper Tool

* `update-bundle-manifest.lua`: check and update package versions in the README
* `generate-placeholder-logos.py`: generated the fictional TUC placeholder logos in
  `images/logos` (needs reportlab; only for regenerating them)
* `make-ctan-metadata.lua`: shows and validates the CTAN submission data of each release unit
  (`--list`, `--show <unit>`, `--deps [<unit>]`, `--matrix`, `--check [<unit>]`: missing texts, field limits, matrix consistency; `--topics [<unit>]`: topic keys against CTAN's list, needs network)
* `make-package-readmes.lua`: writes the generated "Dependencies" section of each package
  README.md from the dependency matrix; run by `l3build tag`, checked before `l3build ctan` (`--check`)
* `ctan-metadata.lua`: library composing a unit's `uploadconfig` from the register
  (`packages.lua`) and the texts in `ctan/<unit>/`; used by `ctan/upload.lua`
* `package-build.lua`: shared portable l3build settings, embedded in each
  generated release build configuration
* `release-build.lua` and `test-release-build.lua`: generate and validate the
  standalone build configurations for all release units
* `check-ctan-archive.py`: checks release ZIPs and can run `l3build check`
  and `doc` from an isolated extracted package (`--check`, `--doc`)
* `bundle-versions.lua`: library reading the module versions from the sources; used by
  `update-bundle-manifest.lua` and by `l3build gittag`
* `legacy-osglecture-rewrites.lua`: rewrites osgbeamer-era lecture sources to the
  osglecture interfaces and reports what still needs a manual decision
* `legacy-osglecture-rewrites.sh`: earlier, purely textual helper for the same
  import (superseded by the Lua tool)

== legacy-osglecture-rewrites.lua

----
texlua tools/legacy-osglecture-rewrites.lua [--check] [--rules=LIST]
  [--project-rules=FILE] INPUT.tex [OUTPUT.tex]
----

The tool knows osgbeamer itself (class, themes, `osglectureref`,
`osgbeamerbib`, the legacy `osglistings`) and standard LaTeX/beamer. Macros,
environments and conventions of a single legacy project -- the files in its
own `Include/` directory -- belong into that project's rules file (see
"Project rules" below), even when they map onto a general osglecture
feature.

The legacy source is never overwritten; `OUTPUT.tex` must not exist. `--check`
only prints the report. Comments and verbatim material are passed through
untouched, arguments are matched with balanced delimiters, and the run aborts
without writing if the brace balance of the result differs from the input.

Rule groups (`--rules=modes,figures,...`; default: all):

[cols="1,4"]
|===
|`modes` |`\only<article>{..}` -> `\lecturemode<longform>{..}`, `\alt<mode>{a}{b}` ->
`\IfLectureModeTF`, `\medskip<mode>`/`\small<mode>`/`\vspace<mode>{..}`/`\footnote<mode>{..}`
-> guarded by `\lecturemode`, size pairs -> `\ModeValue`, `\mode<mode>{..}` blocks,
With verbatim material in the argument: `\only`/`\alt<mode>` ->
`lecturemode*` (`\lecturemodeelse` for the second branch), `\uncover`/`\visible`/`\invisible`
and `\only` with overlays -> `uncoverenv`/`visibleenv`/`invisibleenv`/`onlyenv` (body on its
own line)
|`sections` |`\section<mode>..` -> `\lecturemode<mode>{\section..}`
|`frames` |`[t]`/`[c]`/`[b]` -> `vertical-alignment=...`; a frame with verbatim material
(or `fragile`) -> `frame*`, material after `\begin` on the next line, beamer's title
argument -> `\frametitle`
|`columns` |`twocolumns`: `T` -> `t`, mode specification before the options
|`figures` |`\centerpic` -> `\centering\includegraphics` with `\ModeValue` widths
|`listings` |`\inputminted` -> `\osglistinginput` (the legacy key
`fail` is kept: osglistings shows the same icon); a `tearout` around a single listing ->
`style=paper`, a `codeeditor` around a single listing -> `style=editor` with its `title`,
`fail` and a URL as `link` (comments in the body follow the listing); around anything
else both become `osglistingbox` with the same keys (`tearout[leporello]` ->
`paper-holes`, `codeeditor` `lang=` -> `language=`), the body rewritten as usual;
`\ctearoutbg` -> colour name `ctearoutbg` (define it with `\colorlet` in the project
setup, and `\OsgListingsSetup{paper-color=ctearoutbg}` for the paper colour)
|(always) |material after `\end{...}` of `Verbatim` or `semiverbatim` moves to
the next line
|`references` |`\xref` -> `\olref`, `\xarticleref`/`\xpresentationref` -> `\olref[type=..]`
|`bibliography` |in `literaturelist`: `\bibprolog`/`\bibitem`/`\bibcomment` -> `\litgroup`/`\litentry`/`\litcomment`;
`\PrintBibliography` -> `\printbibliography`. The class option `bib=` is reported; configure
`\LectureProjectSetup{bibliography={...}}` instead
|`class` |`\osgpatchlabel` removed; `\documentclass[..]{osgbeamer}` -> `\documentclass{osglecture}`; after `\lecture` a
title page (`\maketitle`, at the top level). The unit
number comes from the series (`\LectureProjectSetup{unit-numbering={start=N}}` for a
series that does not start at 1); `--chapter=N` forces one for a single unit
(`\OsgLectureDeploymentChapter{N}`)
|===

Mode-qualified overlay specifications such as `<+|handout:0>` are kept:
`osgmodes` evaluates them. Styling commands that carried a mode
(`\textbf<presentation>{..}`) are kept as well; the report prints the
`\MakeOverlayAwareCommand` declarations the project setup needs for them.
Everything without a single counterpart (`\xrefsmart`, `columns`,
unknown box options, ...) is listed with line
numbers under "Manual candidates" -- among them the enumitem
keys `style`/`align`, `\addtocounter{framenumber}` and `\lstinline`.

=== Project rules

`--project-rules=FILE` (repeatable) loads a Lua file that returns a table:

[cols="1,4"]
|===
|`verbatim` |list of environments whose body is passed through untouched (the
project's own transcript or code environments)
|`setup` |`function(api)`, called once before rewriting
|===

`setup` adds rules to `api.H` (commands: `function(s, i, base)` with `i` the
position after the command name, returning the replacement and the position
after the construct, or `nil`) and `api.E` (environments: `function(s, i, base,
env)` with `i` after `\begin{env}`), and entries to the tables `api.REPORT_ONLY`
(command -> `{ topic, advice }`), `api.REPORT_ENV` (environment -> advice),
`api.STYLED` and `api.GUARDED` (command -> argument signature), `api.SWITCH` and
`api.VERB_BEGIN` (name -> `true`). `api.text` is the source with comments and
verbatim material masked, for file-wide checks reported with `api.note(pos,
topic, advice)`. The helpers the built-in rules use are in `api` as well:
`parse`, `balanced`, `angle`, `env_body`, `trim`, `split_keys`, `key_of`,
`pure_mode`, `wrap_mode`, `rewrite`, `listing_options`, `has_verbatim`,
`own_line`, `mask`, `unmask`, `count`, `enabled`. A rule may use its own group
name with `enabled`; `--rules` then selects it like a built-in group.
`tools/testfiles/legacy-rewrites/project-rules.rules.lua` is a small example.

Tests: `texlua tools/test-legacy-rewrites.lua` rewrites each
`tools/testfiles/legacy-rewrites/NAME.tex` and compares the result with `NAME.expected`;
`NAME.report` lists topics the report must name, `NAME.rules.lua` is passed as
project rules. The Linux CI runs it. A project tests its rules with the same
runner: `texlua <osglecture>/tools/test-legacy-rewrites.lua --fixtures=DIR
--project-rules=FILE`.
