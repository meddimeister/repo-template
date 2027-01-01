---
name: ui-review
description: Audit an existing user interface for usability, visual quality and accessibility, reporting ranked findings with screenshots and changing nothing. Use when asked to review, critique or audit a page, flow or whole app, or to find what makes an interface feel unprofessional.
---

# UI review

A review finds and ranks; the owner decides what is fixed. Fixing follows
the `ui-work` skill. The code review of a change is the `review` skill.

Judge against [`../ui-work/DESIGN.md`](../ui-work/DESIGN.md) and
[`../ui-work/QUALITY.md`](../ui-work/QUALITY.md); read both first, and the
project's own design language, which wins over `DESIGN.md`.

## 1. Scope

List the pages and the main tasks in scope, each with the person doing it.
Without a scope in the request, take the app's main tasks from the spec's use
cases. Done when every page in scope belongs to a task, and each has
screenshots on phone and desktop, light and dark (see "Screenshots" in
`ui-work`).

## 2. Look

Before reading the code, go through each task from start to end as that
person, then each screenshot with "Critique" in `DESIGN.md`. Compare pages
side by side: the same part looking or behaving differently is a finding.
Done when every screenshot has been viewed.

## 3. Test

Run the app and go through every section of `QUALITY.md`: keyboard only,
worst-case content, 320 px width, enlarged text, reduced motion, errors and
empty states, measured contrast in both themes. Then search the code for the
same cause elsewhere. Done when every section has a result: holds, a
finding, or not checked with the reason.

## 4. Report

Confirm each finding in the running app or by a measurement; mark one that
rests on the code alone as such. Merge findings with one cause. Rank them:

1. **Blocks:** someone cannot complete a task, or is misled.
2. **Hinders:** the task takes more effort, or a WCAG AA criterion fails.
3. **Polish:** visibly imprecise or inconsistent.

Taste without a consequence for the person is left out. Tell the owner the
overall judgement in two sentences, then the findings that matter most, each
with its place, its effect on the person, the fix and a screenshot, and the
count of the rest. Name what was not checked. Then ask which to fix, with
your recommendation. Keep the full list for the owner's request.
