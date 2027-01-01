# Quality floor

Every interface meets this. Accessibility follows WCAG 2.2 level AA (numbers
in brackets are its success criteria); values beyond it are marked "aim".
Check in the running app. An automated accessibility checker, where the
project has one, finds only part of this.

## States

- Every control: rest, hover, focus, pressed, disabled, and busy where it
  starts work. A disabled control's reason is visible.
- Every view with data: loading, empty, no search result, error with a way to
  retry, partial data, no permission.
- Loading keeps the layout in place. A running action cannot be started
  twice, and input survives a failure.
- Deleting or overwriting offers undo, or asks first, naming the thing.
- Page, filter, tab and selection live in the address: reload, back and a
  shared link restore them.

## Difficult content

Try believable worst cases, entered through the data and not the markup:

- a long name, a long unbroken email, address or file name, and a one-letter
  name; accents, other scripts, and right-to-left text in names
- a missing optional value or image
- 0, 1 and very many entries; very large, negative and changing numbers
- the longest language the app offers
- markup characters, shown as plain text

Nothing overflows, overlaps or pushes an action out of reach. Names wrap;
secondary text may be cut when the full text is reachable by keyboard and
touch; numbers, amounts and dates are never cut. Dates, numbers and plurals
come from the platform's locale functions (`Intl`).

Usual causes: a flex or grid child without `min-width: 0`, an icon without
`flex-shrink: 0`, a long string without `overflow-wrap: anywhere`.

## Keyboard and focus

- The whole task works without a mouse, in a sensible order, without a trap
  (2.1.1, 2.1.2, 2.4.3).
- Focus is always visible (2.4.7), at 3:1 contrast (1.4.11), and not hidden
  behind sticky bars (2.4.11).
- A dialog takes focus, keeps it, closes with Escape and returns focus to
  its opener; the native `<dialog>` opened with `showModal()` does most of
  this. After a deletion, focus lands on a sensible neighbour.
- Dragging (2.5.7) and multi-finger or path gestures (2.5.1) have a
  single-click alternative.

## Structure and names

- Native elements first: `<button>` acts, `<a href>` navigates, `<label>`
  names a field, `<table>` holds a table. A custom widget follows the
  matching pattern of the ARIA Authoring Practices Guide completely,
  keyboard included.
- Every control has a name that contains its visible text (4.1.2, 2.5.3);
  icon-only buttons too. Decorative images are hidden from assistive
  technology, others described (1.1.1).
- One main heading, levels without gaps, landmarks, a page title per view and
  the page language set (1.3.1, 2.4.2, 3.1.1).
- Messages that appear without taking focus are announced (4.1.3).

## Contrast and perception

- Text 4.5:1, large text 3:1 (24 px, or 18.66 px bold) (1.4.3); borders and
  icons needed to recognise a control or its state, and parts of charts, 3:1
  (1.4.11). Measure the colours in both themes, on the ground they actually
  sit on, placeholders and hover included.
- Colour is never the only carrier of meaning (1.4.1).
- Reduced motion is respected: movement goes, a short fade may stay. Anything
  moving by itself for over 5 seconds can be paused (2.2.2).

## Forms

- A visible label for each field; a placeholder is only an example (3.3.2).
- The right input type, `inputmode` and `autocomplete` (1.3.5); pasting
  works, password managers work (3.3.8).
- Check when a field is left or the form is sent, not at the first
  keystroke. The error stands at the field in text, is linked to it
  (`aria-invalid`, `aria-describedby`), and sending moves focus to the first
  one (3.3.1, 3.3.3).
- Nothing already given is asked again (3.3.7). Leaving with unsaved input
  warns or keeps it.

## Screen sizes and touch

- No sideways scrolling of the page at 320 px width, and usable at 200 %
  text size (1.4.10, 1.4.4); wide tables, maps and diagrams scroll inside
  their own area. Also look between the tested sizes and at a very wide one.
- Targets are at least 24 by 24 px or spaced accordingly (2.5.8); aim for 44
  by 44 on touch screens.
- Nothing is reachable by hover alone; what opens on hover can be dismissed,
  hovered and stays (1.4.13). Zooming is never disabled.
- Fields use at least 16 px text on phones, or iOS zooms in. Fixed bars
  respect the safe areas and the on-screen keyboard.

## Speed

- A press gives visible feedback within about 100 ms; longer work shows
  progress.
- Aim at the Core Web Vitals: largest content within 2.5 s, interaction to
  next paint within 200 ms, layout shift below 0.1.
- Images have dimensions, long lists load in parts, and a new dependency is
  worth its size.

## Code

- Values come from tokens, parts from the shared components. A new token or
  component is added to the shared place, with its use noted there.
- No rule exists only to override another; a style that lost its last use is
  removed.
