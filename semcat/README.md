# semcat

`semcat` assigns passages to named, visually distinguishable semantic
categories such as “required”, “supplementary”, or “background”. Categories
can mark short inline passages, longer material spanning paragraphs and pages,
or floating explanations outside the main reading flow. They can also point
readers to related material with QR-code annotations.

Category styling can use colour, symbols, boxes, or continuous margin bars,
which keeps distinctions usable in colour-limited output. Optional integration
with `osgstyler` supplies theme-aware colours and decorations, while
`osgmodes` can restrict annotations to selected document variants.

The package supports tagged-PDF output and preserves the distinction between
annotations within the reading flow and supplementary floating material.
Continuous margin bars require LuaLaTeX.

For the complete interface and examples, run `texdoc semcat`.

<!-- BEGIN DEPENDENCIES -->
## Dependencies

Selected dependencies are listed below; the usual LaTeX packages loaded
by the code are not listed.

- Optionally used: `osgmodes`, `osgstyler`
- Required to build the documentation (`l3build doc`): `langselect`, `osgdoc`
- Required to run the test suite (`l3build check`): `osgmodes`, `osgstyler`
<!-- END DEPENDENCIES -->
