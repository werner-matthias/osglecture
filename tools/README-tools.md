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
texlua tools/legacy-osglecture-rewrites.lua [--check] [--rules=LIST] INPUT.tex [OUTPUT.tex]
----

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
`\pipar` -> `\prespar`. With verbatim material in the argument: `\only`/`\alt<mode>` ->
`lecturemode*` (`\lecturemodeelse` for the second branch), `\uncover`/`\visible`/`\invisible`
and `\only` with overlays -> `uncoverenv`/`visibleenv`/`invisibleenv`/`onlyenv` (body on its
own line)
|`sections` |`\section<mode>..` -> `\lecturemode<mode>{\section..}`
|`frames` |`[t]`/`[c]`/`[b]` -> `vertical-alignment=...`; a frame with verbatim material
(or `fragile`) -> `frame*`, material after `\begin` on the next line, beamer's title
argument -> `\frametitle`
|`columns` |`twocolumns`: `T` -> `t`, mode specification before the options
|`figures` |`\centerpic` -> `\centering\includegraphics` with `\ModeValue` widths;
`artfigure`/`arttable` -> `figure`/`table` with `\caption`/`\label`
|`semcat` |`catbar` -> `SemCatMark`, `catbox` -> `SemCatExplain`, `\qr` -> `\SemCatQR`,
`\OsgDefineCategory` -> `\SemCatDefine`
|`listings` |`\rusteditor`, `\inputminted` -> `\osglistinginput`; a `tearout` around a
single listing -> `style=paper`; `\ctearoutbg` -> colour name `ctearoutbg` (define it
with `\colorlet` in the project setup)
|`terminals` |`terminal` -> `ansiterm` (an inner `Verbatim` is unwrapped; with
`commandchars` its TeX commands become `escapeinside` segments), `termexec` ->
`ansitermexec` (`cwd=code` or from `codedir=`; `^^J` becomes the line end, lines without it
are joined, TeX comment lines vanish); material after `\end{...}` of a transcript,
`Verbatim` or `semiverbatim` moves to the next line
|`references` |`\xref` -> `\olref`, `\xarticleref`/`\xpresentationref` -> `\olref[type=..]`
|`bibliography` |in `literaturelist`: `\bibprolog`/`\bibitem`/`\bibcomment` -> `\litgroup`/`\litentry`/`\litcomment`;
`\PrintBibliography` -> `\printbibliography`. The class option `bib=` is reported; configure
`\LectureProjectSetup{bibliography={...}}` instead
|`class` |`\osgpatchlabel` removed; `\documentclass[..]{osgbeamer}` -> `\documentclass{osglecture}`; after `\lecture` a
title page (`\maketitle`, at the top level). The unit
number is continued from the previous unit of the series; `--chapter=N` forces one
(`\OsgLectureDeploymentChapter{N}`), which only the first unit of a series that does
not start at 1 needs
|===

Mode-qualified overlay specifications such as `<+|handout:0>` are kept:
`osgmodes` evaluates them. Styling commands that carried a mode
(`\textbf<presentation>{..}`) are kept as well; the report prints the
`\MakeOverlayAwareCommand` declarations the project setup needs for them.
Everything without a single counterpart (`\xrefsmart`, `\pipar`, `columns`,
`tearout` around arbitrary content, project boxes, ...) is listed with line
numbers under "Manual candidates" -- among them paths into `../include/`, the enumitem
keys `style`/`align`, `\addtocounter{framenumber}`, `\lstinline`, and a `\label` of a
figure around a `catbox` (kept behind `SemCatExplain`, where it refers to the wrong
counter).

Tests: `texlua tools/test-legacy-rewrites.lua` from the repository root rewrites each
`tools/testfiles/legacy-rewrites/NAME.tex` and compares the result with `NAME.expected`;
`NAME.report` lists topics the report must name. The Linux CI runs it.
