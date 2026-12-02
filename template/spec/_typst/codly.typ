// Stand-in for the codly package's `codly.new(...)`, imported as a module by
// deps.typ. Renders a code block in the style of base.typ.
// typsphinx emits `codly.new(raw(..., block: true, lang: ...), number-enabled:
// ..., offset: ..., highlighted: (...), skip-last-empty: ...)`.
#let new(
  code,
  number-enabled: true,
  offset: 0,
  highlighted: (),
  skip-last-empty: true,
) = {
  show raw.line: line => {
    let marked = (line.number + offset) in highlighted
    let number = if number-enabled {
      box(width: 2em, text(fill: luma(140), str(line.number + offset)))
    }
    if marked {
      box(fill: rgb("#fff3c4"), outset: (y: 0.18em), width: 100%, number + line.body)
    } else {
      number + line.body
    }
  }
  set align(left)  // a captioned listing sits in a (centred) figure
  block(
    width: 100%,
    inset: (x: 0.9em, y: 0.7em),
    radius: 2pt,
    fill: luma(247),
    stroke: 0.5pt + luma(215),
    code,
  )
}
