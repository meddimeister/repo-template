---
name: ui-work
description: Change what a user interface looks like, showing the owner screenshots before, proposals built from the real code, and after. Use when asked to change a page's layout, styling, components or design language.
---

# UI work

The owner judges a user interface by looking at it, not by reading a diff.
Every UI change therefore goes through three rounds of screenshots in the
chat: **before**, **proposals**, **after**. Screenshots come from the real
app with real data, never from mockups drawn by hand.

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

Take and send the screenshots of the current state. Name in one line per
point of the request what you see wrong or missing in them. This catches
misunderstandings before any code is written. Done when the owner has seen
every page the request touches, light and dark.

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
- Screenshot every proposal at the same states as the before, in both themes, and send them
  in a row per point, labelled A, B, C.
- Then ask the owner to choose, one question per point, with your
  recommendation first.

Done when the owner has chosen for every point.

## 3. After

Build what was chosen properly: remove the flags and the proposals that
lost, and apply a chosen pattern **everywhere** the same thing appears, not
only on the page in question (search the code for every use of the
component or style). Update tests and the spec's UI section where they
describe the old look. Run the full checks.

Take the screenshots again and send each beside its before, labelled
"Before" and "After". Done when the checks pass and the owner has seen every
after, light and dark.
