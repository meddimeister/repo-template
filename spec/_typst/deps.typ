// Replacement for typsphinx's generated /_typsphinx/deps.typ (set via
// `typst_dependencies` in conf.py).
//
// typsphinx's default imports five Typst Universe packages (codly,
// codly-languages, mitex, gentle-clues, diagraph), which Typst downloads at
// compile time. That breaks the hermetic Bazel build, and their colourful
// look does not suit a specification. This file provides the few names the
// generated markup actually calls, in plain Typst and in the style of
// base.typ. No packages, no network.

// --- Admonitions (gentle-clues API) ---------------------------------------------
// typsphinx emits `info({...}, title: ...)` etc. for note, warning, tip,
// todo, error, danger, ... directives.
#let _admonition(accent, default-title) = (body, title: none) => block(
  width: 100%,
  breakable: true,
  above: 1.2em,
  below: 1.2em,
  inset: (left: 0.9em, right: 0.8em, top: 0.55em, bottom: 0.65em),
  stroke: (left: 1.5pt + accent),
  fill: accent.lighten(94%),
)[
  #set par(justify: false)
  #block(below: 0.55em, text(size: 0.8em, weight: "semibold", fill: accent.darken(10%),
    tracking: 0.06em, upper(if title == none { default-title } else { title })))
  #body
]

#let info = _admonition(rgb("#2b5a8a"), "Note")
#let tip = _admonition(rgb("#2f6f4f"), "Tip")
#let task = _admonition(rgb("#7a5c1e"), "Todo")
#let warning = _admonition(rgb("#9a5b13"), "Warning")
#let error = _admonition(rgb("#9b2c2c"), "Error")
#let danger = _admonition(rgb("#9b2c2c"), "Danger")

// --- Code blocks (codly API) -------------------------------------------------------
// typsphinx emits `codly.new(raw(...), ...)`, so `codly` must be a module.
// typsphinx copies this whole directory to /_template/typst/.
#import "/_template/typst/codly.typ"

// --- Maths (mitex API) and Graphviz (diagraph API) -------------------------------------
// The spec uses neither; fail loudly instead of downloading packages.
#let mi(src) = panic("LaTeX maths needs the mitex package, which this build does not ship")
#let mitex(src) = panic("LaTeX maths needs the mitex package, which this build does not ship")
#let render(..args) = panic("Graphviz diagrams need the diagraph package; use PlantUML instead")

// Applied by every generated file through `#show: typsphinx-init`.
#let typsphinx-init(body) = body
