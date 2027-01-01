# Design decisions

Guidance for the choices a request leaves open. Values here are starting
points for a project without its own; an existing token or pattern wins.

## Kind of page

- **Working** (app, dashboard, settings): the tool disappears into the task.
  Familiar controls in familiar places, restrained colour, dense where people
  compare, the same part looking the same on every page. Distinction comes
  from precision.
- **Reading** (docs, guides): structure for finding and understanding; 65 to
  75 characters per line, clear headings, quiet surroundings.
- **Persuading** (landing page): one clear point of view taken from the
  subject itself, one memorable element, everything around it quiet.

## Hierarchy and structure

- One thing leads each view: the answer or action the person came for.
  Squint at the screenshot; it is still the first thing visible.
- One primary action per view. Others are secondary, rare ones go in a menu.
- Order follows the task, not the data model. The facts a decision needs
  are visible where it is made.
- Show what most people need now and reveal the rest on demand. Group long
  sets of choices under names people would use.
- Show information with position, size and weight before adding boxes,
  borders, badges or colour. Each remaining line and box separates something.
- Edit in place or on the page; a dialog is for a short task that must
  interrupt.

## Layout and space

- Every distance comes from the spacing scale. Related things sit close,
  groups sit clearly apart, a heading sits closer to its own content than to
  what precedes it.
- Align to few edges. Text aligns to its start, numbers to their end.
- On a small screen the structure changes (columns stack, a table becomes a
  list, navigation moves), rather than everything shrinking.

## Type

- One family is enough for a working page; few sizes from one scale, and
  weight before size to separate levels.
- Body text at 1.4 to 1.6 line height; numbers people compare in tabular
  figures; monospace for code only.

## Colour and themes

- Colours are tokens named by role (ground, text, line, accent, good, bad).
  Accent marks what is selected or actionable; state colours mark states only.
- The dark theme is designed, not inverted: raised surfaces get lighter,
  colours are less saturated, shadows give way to lines.

## Motion

Ask in this order, and stop at the first no:

1. Does it show feedback, a change of state or where something came from?
2. Is it seen rarely enough not to slow people down? Actions from the
   keyboard or repeated all day change instantly.

Any motion left is short (100 to 250 ms, dialogs and drawers up to 400 ms),
starts fast and slows down (`ease-out`), moves only `transform` and
`opacity`, names its properties, can be interrupted, and leaves faster than
it enters.

## Interface text

- Name things in the person's words, the glossary's terms first, and give
  one thing one name through the whole flow.
- A button says its result ("Save changes"), and the confirmation repeats
  the verb ("Changes saved").
- An error says what happened and the next step, next to its cause.
- An empty page says what will appear and offers the action that fills it.
- Cut every sentence the page works without. A page that needs an
  explanation is redesigned first.

## Critique

Look at the screenshots as a strict design lead who did not build them, one
at a time. Name the concrete defect and its place, not an impression:

1. **Task:** can the person see within seconds where they are, what matters
   and what to do next?
2. **Feedback:** does every action show that it worked, is running or failed,
   and is there a way back?
3. **Consistency:** is each part the same as elsewhere in the app, and each
   value a token?
4. **Precision:** edges line up, spacing is even within a group, icons share
   one size and stroke, nothing is clipped or wraps badly.
5. **Removal:** what can go without loss? Remove it.
6. **Generic look:** would the page fit any other product unchanged? These
   marks of a generated page each need a reason from the content:
   - equal rounded cards with icon, heading and a line of text; cards in cards
   - a pill or badge on everything; a coloured bar down one side of a box
   - small all-caps labels above headings; facts joined by middle dots
   - a big number with a small label where nobody needs the number
   - gradients, glass, glows, and emoji as icons
   - sentences explaining the page, raw identifiers, dashes for empty values
   - everything fading or sliding in
