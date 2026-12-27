# osgmodes — Portable document modes for LaTeX

`osgmodes` lets authors share content between presentations, handouts,
scripts, and other document variants without committing the source to one
document class. It brings Beamer/`ltx-talk`-style mode selection to ordinary
LaTeX classes and supports project-defined modes with shared parent modes.

Besides conditional passages, the package provides mode-dependent values and
commands as well as integration with overlay-aware presentation classes.
Optional source filtering is available with LuaLaTeX.

For the complete (English or German) documentation, run `texdoc osgmodes`.

<!-- BEGIN DEPENDENCIES -->
## Dependencies

Selected dependencies are listed below; the usual LaTeX packages loaded
by the code are not listed.

- Required to build the documentation (`l3build doc`): `langselect`, `osgdoc`
<!-- END DEPENDENCIES -->
