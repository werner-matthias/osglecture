# osgstyler

`osgstyler` provides reusable, template-based styles for LaTeX documents. It
keeps semantic choices in document code independent of the fonts, colours,
measurements, decorations, and inline rendering chosen by a visual theme.

Named palettes and portable roles make themes interchangeable across document
types. Ordered colour series support material whose colours distinguish data
or categories rather than semantic roles. Named decorations describe such
effects as lines, backgrounds, frames, margin marks, and affixes without
binding them to one particular way of rendering.

Inline styles combine these resources with semantic roles and can be attached
to familiar author commands. Optional integration connects styles to
`osgmodes`, `lttalk-theme`, and LuaLaTeX-based decoration rendering.

Its public interface is still pre-1.0 and may change before the first stable
release.

For the complete interface and examples, run `texdoc osgstyler`.

<!-- BEGIN DEPENDENCIES -->
## Dependencies

Selected dependencies are listed below; the usual LaTeX packages loaded
by the code are not listed.

- Required to build the documentation (`l3build doc`): `langselect`, `osgdoc`
- Required to run the test suite (`l3build check`): `osgmodes`
<!-- END DEPENDENCIES -->
