AI agents
=========

AI agents (Claude Code) work in the repository under the same rules as
people: the ground rules in ``CLAUDE.md``, which every agent reads first.
This page describes how they work with the owner and which skills they use.

Working with the owner
----------------------

* **Manager level.** Agents report short and outcome first: what is now
  true, then only the decisions and blockers that need the owner, in about
  100 words. Details (steps, commands, file names, test counts, logs) only
  when the owner asks. A Claude Code output style
  (``.claude/output-styles/owner.md``, set in ``.claude/settings.json``)
  applies this to every reply, more firmly than ``CLAUDE.md`` can.
* **Checks without asking.** ``.claude/settings.json`` lets agents run
  ``bazel build`` and ``bazel test`` (and the Rust formatter, with Rust),
  ``cd``, ``grep`` and ``python3`` without a permission prompt: inside the
  dev container they build, check, search and script. ``sed`` still asks,
  since it edits files in place. Bazel keeps what it builds outside the
  workspace (``~/.cache/bazel``; ``bazel-bin``, ``bazel-out`` and
  ``bazel-testlogs`` are links into it), so the settings name that folder
  as one agents work in: reading a test log or a built file there, by its
  link or its real path, asks no one, in the main checkout and in every
  worktree.
* **Decisions, not facts.** Agents ask the owner only for decisions, each as
  a short question with a recommendation; facts they look up themselves.
* **One worktree per session.** Several agents work at the same time, each
  in a git worktree of its own under ``.claude/worktrees/``; the main
  checkout belongs to the owner. A Claude Code ``PreToolUse`` hook
  (``.claude/hooks/worktree.sh``) stops the first edit a session makes in
  the main checkout. All worktrees share the build cache
  (``--disk_cache``, see :doc:`build`), so a new one builds only its own
  changes; its build folder goes with it when it is removed.
* **Direct wording.** No heading, label, comment or sentence starts with a
  question word that asks nothing ("What the parser does", "How caching
  works"): texts name the thing or state the fact. Real questions keep their
  question mark. ``//:lint.wording`` checks it.
* **Both themes.** Work on a user interface is checked and shown in the
  light and the dark theme, on every screen size (skill ``ui-work``).
* **A quality floor for user interfaces.** Every user interface meets the
  floor in ``.claude/skills/ui-work/QUALITY.md``: all states, difficult
  content, keyboard, WCAG 2.2 level AA, screen sizes and speed. Design
  choices follow the project's design language first, then ``DESIGN.md``
  beside it.
* **Token economy.** ``CLAUDE.md`` is loaded into every conversation, so it
  holds ground rules and pointers; the reference is this chapter. Agents read
  only what a task needs and use subagents only for broad searches or where a
  skill calls for them.
* **The spec stays human.** Agents correct language and markup, draw
  diagrams and keep IDs and links consistent; they write content only when
  the owner has stated or confirmed it.
* **Spec and code stay consistent.** When code changes behavior the spec
  describes, the agent updates the Repository chapter or proposes wording
  for the project's chapters, and states when the spec is not affected. A
  Claude Code ``Stop`` hook (``.claude/settings.json``,
  ``.claude/hooks/spec-sync.sh``) enforces it: when the change set
  (uncommitted changes and unpushed commits) touches code but not
  ``spec/``, it stops the agent once per change set and has it check the
  spec first.

Skills
------

A *skill* is a packaged instruction an agent loads when it needs it
(``.claude/skills/<name>/SKILL.md``). The set is adapted from
`Matt Pocock's skills <https://github.com/mattpocock/skills>`_ (MIT), at a
commit recorded in ``.claude/skills/README.md``: copied into the template, so
every repository uses the same version and gets changes with template
updates. ``.claude/skills/CONVENTIONS.md`` maps the skills onto this
repository: the glossary and decisions are in the spec, tests are Bazel
targets traced to requirements, and GitHub is the issue tracker.

.. list-table::
   :header-rows: 1
   :widths: 22 13 65

   * - Skill
     - Invoked by
     - Purpose
   * - ``grill-me``
     - owner
     - Interview about a plan, in rounds, until every decision is settled
   * - ``grill-with-docs``
     - owner
     - The same, writing settled terms and decisions into the spec
   * - ``to-tickets``
     - owner
     - Break a plan into tracer-bullet GitHub issues with blocking edges
   * - ``implement``
     - owner
     - Build an issue or plan test-first, then review and commit
   * - ``handoff``
     - owner
     - Compact the session into a handoff document for a fresh agent
   * - ``retro``
     - owner
     - Suggest improvements to the agent environment after a session
   * - ``grilling``, ``domain-modeling``
     - agent
     - The interview primitive; sharpening terms and decisions in the spec
   * - ``tdd``
     - agent
     - Red-green loop at agreed seams, tests as Bazel targets
   * - ``diagnosing-bugs``
     - agent
     - Diagnosis that starts by building a tight, failing feedback loop
   * - ``review``
     - agent
     - Two-axis review of a change: the standards and the spec
   * - ``prototype``, ``research``
     - agent
     - Throwaway code for one design question; cited research notes
   * - ``ui-work``
     - agent
     - UI changes shown as screenshots: before, proposals from the real
       code, after; holds the design guidance and the quality floor
   * - ``ui-review``
     - agent
     - Audit of an existing user interface: ranked findings, nothing changed
   * - ``codebase-design``, ``pr``, ``writing-for-agents``
     - agent
     - Deep-module vocabulary; pull request bodies; writing for agents

A typical flow: ``/grill-with-docs`` to settle an idea (glossary, use cases,
decisions), ``/to-tickets`` to slice it into issues, ``/implement`` per issue
(``tdd``, then ``review``), ``/retro`` to improve the environment.
``bazel test //:docs.check`` checks that the skills call public targets only.

Skills are template-owned: improvements go to the template, like any other
generic change.
