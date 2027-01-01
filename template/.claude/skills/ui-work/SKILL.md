---
name: ui-work
description: Build or change a user interface to a professional standard, showing the owner screenshots before, proposals built from the real code, and after. Use when building a page or component, or changing layout, styling, interaction, interface text or design language.
---

# UI work

The owner judges a user interface by looking at it, not by reading a diff.
Every UI change therefore goes through three rounds of screenshots in the
chat: **before**, **proposals**, **after**. Screenshots come from the real
app with real data, never from mockups drawn by hand.

Two references set the standard:

- [`DESIGN.md`](DESIGN.md), the design decisions: hierarchy, layout, type,
  colour, motion, text. Read it before proposing or building anything that
  leaves room for design.
- [`QUALITY.md`](QUALITY.md), the floor every interface meets: states,
  difficult content, keyboard, accessibility, screen sizes, speed. Read it
  before writing UI code, however small the change.

The owner's word, then the project's design language, win over both, except
that a request which breaks the accessibility floor is raised with the owner
first.

## Screenshots

Use the project's own way to render pages in a browser: usually its browser
tests, which save a screenshot at each interesting state (the project's
`CLAUDE.md` notes say where). If no test reaches the state you need, add a
screenshot to the test that comes closest; that screenshot stays, so the
next UI change can use it.

- Take every page the change touches, on each screen size the tests cover
  (phone and desktop), and always in both the light and the dark theme, also
  when the request names only one. Judge each on its own: contrast, borders,
  icons, charts and states such as hover, focus and disabled.
- Look at each screenshot yourself before sending it: crop or retake one
  that hides the part in question.
- Show them in the chat: send each file with the tool that puts files in
  front of the user (`SendUserFile` in Claude Code), captioned with what
  it shows ("Before: case history, desktop"). Without such a tool, give the
  absolute file path.

## 1. Before

Settle the frame first, from the spec, the code and the design language
(tokens, shared components, the style sheet's own notes); ask only what they
leave open:

- **Person and task:** the person on this page, the one task they came for,
  the device and how often.
- **Kind of page:** *working* (app, dashboard, settings), *reading* (docs,
  guides) or *persuading* (landing page). `DESIGN.md` differs by kind.
- **Existing parts:** the tokens and components this change reuses.

Take and send the screenshots of the current state. Name in one line per
point of the request what you see wrong or missing in them. This catches
misunderstandings before any code is written. For a new page, show the page
people come from and the nearest existing one instead. Done when the owner
has seen every page the request touches, light and dark.

## 2. Proposals

For each point of the request that leaves room for design, build two or
three proposals **in the real code**: the real components, styles and data,
switched by a throwaway flag or kept on a `prototype/<topic>` branch (see the
`prototype` skill, UI branch). Points the request already settles get no
proposals; build them as asked.

- Proposals differ where the choice matters (layout, hierarchy, what stands
  out), not only in colour.
- Each follows the project's existing design language unless the request
  is to change it; say which existing pattern each one reuses.
- Screenshot every proposal at the same states as the before, in both themes.
- Critique each against `DESIGN.md`, "Critique", and fix what you find
  before the owner sees it.
- Send them in a row per point, labelled A, B, C. Then ask the owner to
  choose, one question per point, with your recommendation first.

Done when the owner has chosen for every point.

## 3. After

Build what was chosen properly: remove the flags and the proposals that
lost, and apply a chosen pattern **everywhere** the same thing appears, not
only on the page in question (search the code for every use of the
component or style). Update tests and the spec's UI section where they
describe the old look.

Then go through every section of `QUALITY.md` that the change touches, in
the running app and not from the code alone, and fix what fails. Behaviour
worth keeping (a keyboard path, an error state, long content) becomes a
browser test. Run the full checks.

Take the screenshots again and send each beside its before, labelled
"Before" and "After". Done when the checks pass, every touched section of
`QUALITY.md` holds, and the owner has seen every after, light and dark. Tell
the owner of any point that does not hold or that you could not check.
