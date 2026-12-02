// Typst template for the PDF edition of the specification.
//
// typsphinx picks this file up automatically (it shadows its built-in
// templates/base.typ) and calls `project` with the values from conf.py:
// title, authors, date (= Sphinx `release`), lang and the toctree options.
//
// Look: a classic technical-report layout. Serif body text, numbered
// chapters with per-chapter figure/table numbers, running header with the
// current chapter, light booktabs-style tables.

#import "/_typsphinx/deps.typ": *

#let accent = rgb("#1f3a5f")
#let muted = luma(105)

// The root document's title is a level-1 heading; it goes on the title page,
// so chapters (level 2) are numbered 1, 2, ... and sections 1.1, 1.2, ...
#let _heading-numbering(..n) = {
  let parts = n.pos()
  if parts.len() > 1 { numbering("1.1", ..parts.slice(1)) }
}

// Figures, tables and listings are numbered per chapter: 4.1, 4.2, ...
#let _per-chapter(n) = context {
  let levels = counter(heading).get()
  let chapter = if levels.len() > 1 { levels.at(1) } else { 0 }
  numbering("1.1", chapter, n)
}

// The chapter shown in the running header: the first one starting on this
// page, otherwise the last one started before it.
#let _current-chapter() = {
  let this-page = here().page()
  let chapters = query(heading.where(level: 2))
  let starting = chapters.filter(c => c.location().page() == this-page)
  let before = chapters.filter(c => c.location().page() < this-page)
  let chapter = if starting.len() > 0 { starting.first() } else if before.len() > 0 { before.last() }
  if chapter != none {
    let num = counter(heading).at(chapter.location())
    if num.len() > 1 { [#num.at(1)#h(0.6em)] }
    chapter.body
  }
}

#let project(
  title: "",
  authors: (),
  date: none,
  toctree_maxdepth: 2,
  toctree_numbered: false,
  toctree_caption: "Contents",
  papersize: "a4",
  fontsize: 10.5pt,
  lang: "en",
  body,
) = {
  set document(title: title, author: authors)

  // --- Page ------------------------------------------------------------------
  set page(
    paper: papersize,
    margin: (x: 2.6cm, top: 3cm, bottom: 2.7cm),
    header: context {
      if here().page() > 1 {
        set text(size: 0.8em, fill: muted)
        grid(
          columns: (1fr, auto),
          smallcaps(title), _current-chapter(),
        )
        v(-0.45em)
        line(length: 100%, stroke: 0.4pt + luma(175))
      }
    },
    footer: context {
      if here().page() > 1 {
        set text(size: 0.8em, fill: muted)
        align(center, counter(page).display("1 / 1", both: true))
      }
    },
  )

  // --- Text ------------------------------------------------------------------
  set text(font: "Libertinus Serif", size: fontsize, lang: lang)
  set par(justify: true, leading: 0.62em, spacing: 1.05em)
  show raw: set text(font: "DejaVu Sans Mono", size: 0.84em)
  show raw.where(block: false): it => box(
    fill: luma(243), inset: (x: 0.22em), outset: (y: 0.22em), radius: 1.5pt, it,
  )
  show link: it => text(fill: accent, it)
  set list(indent: 0.6em, marker: ([•], [–]))
  set enum(indent: 0.6em)
  set terms(spacing: 1.1em, hanging-indent: 1.2em)

  // --- Headings --------------------------------------------------------------
  set heading(numbering: _heading-numbering)
  show heading.where(level: 1): none
  show heading: set text(fill: accent)
  show heading.where(level: 2): it => {
    counter(figure.where(kind: image)).update(0)
    counter(figure.where(kind: table)).update(0)
    counter(figure.where(kind: raw)).update(0)
    v(2.2em, weak: true)
    block(text(size: 1.55em, weight: "bold", {
      if it.numbering != none {
        counter(heading).display(it.numbering)
        h(0.7em)
      }
      it.body
    }))
    v(1em, weak: true)
  }
  show heading.where(level: 3): it => {
    v(1.5em, weak: true)
    block(text(size: 1.15em, weight: "bold", {
      if it.numbering != none {
        counter(heading).display(it.numbering)
        h(0.6em)
      }
      it.body
    }))
    v(0.8em, weak: true)
  }
  show heading.where(level: 4): it => {
    v(1.2em, weak: true)
    block(text(weight: "bold", style: "italic", it.body))
    v(0.6em, weak: true)
  }

  // --- Figures, tables, listings --------------------------------------------------
  set figure(numbering: _per-chapter, gap: 0.9em)
  set figure.caption(separator: [. ])
  show figure.caption: it => text(size: 0.9em)[
    #text(weight: "semibold", fill: accent)[#it.supplement #it.counter.display(it.numbering)]#it.separator#it.body
  ]
  show figure.where(kind: table): set figure.caption(position: top)
  show figure.where(kind: raw): set figure.caption(position: top)
  show figure: set block(above: 1.6em, below: 1.6em)
  // Diagrams stay where they are in the text (a spec reads top to bottom),
  // but very tall ones are scaled down so they share a page with the text
  // around them instead of leaving half a page empty.
  show image: it => context {
    let max-height = 13cm
    let size = measure(it)
    if size.height > max-height {
      let factor = max-height / size.height * 100%
      scale(factor, reflow: true, it)
    } else { it }
  }

  set table(
    inset: (x: 0.55em, y: 0.5em),
    align: left,
    stroke: (x, y) => (
      top: if y == 0 { 0.9pt + black } else if y == 1 { 0.5pt + black } else { none },
      bottom: 0.3pt + luma(185),
    ),
  )
  show table.cell.where(y: 0): set text(weight: "bold")
  show table: set par(justify: false)

  // --- Title page ---------------------------------------------------------------
  page(header: none, footer: none)[
    #v(1fr)
    #text(size: 1em, fill: accent, tracking: 0.18em, weight: "semibold", upper[Specification])
    #v(0.5em)
    #text(size: 2.6em, weight: "bold", title)
    #v(0.2em)
    #line(length: 100%, stroke: 1.2pt + accent)
    #v(1.2em)
    #grid(
      columns: (auto, 1fr),
      column-gutter: 1.6em,
      row-gutter: 0.75em,
      text(fill: muted)[Version], [#date],
      text(fill: muted)[Authors], authors.join(", "),
    )
    #v(2.4fr)
  ]

  // --- Contents -------------------------------------------------------------------
  block(text(size: 1.55em, weight: "bold", fill: accent, toctree_caption))
  v(1em)
  show outline.entry.where(level: 2): it => {
    v(0.9em, weak: true)
    strong(it)
  }
  outline(
    title: none,
    target: selector(heading.where(level: 2)).or(heading.where(level: 3)),
    indent: 1.6em,
  )
  pagebreak()

  body
}
