Requirements
============

.. note::
   Requirements use the keywords *shall* (mandatory), *should* (recommended)
   and *may* (optional). Each has a stable ID of the form
   ``REQ-<area>-<number>`` that is never reused, a statement, a rationale, a
   verification method (Test, Inspection, Analysis, Demonstration) and the use
   cases it satisfies. Reference one with ``:need:`REQ-GEN-001```.

Generation
----------

.. req:: Create on GitHub
   :id: REQ-GEN-001
   :satisfies: UC-1
   :rationale: Starting an idea takes one click.
   :verification: Demonstration

   A repository created with "Use this template" shall be initialized
   automatically, using its name and description as the template answers.

.. req:: Create locally
   :id: REQ-GEN-002
   :satisfies: UC-2
   :rationale: Works without GitHub.
   :verification: Test

   A repository shall be creatable with ``copier copy`` from the template
   repository.

.. req:: Works out of the box
   :id: REQ-GEN-003
   :satisfies: UC-1, UC-2
   :rationale: The first commit of an idea is already green.
   :verification: Test (template CI renders and builds an example)

   A freshly generated repository shall build and pass its tests without any
   edits.

Build
-----

.. req:: Hermetic builds
   :id: REQ-BLD-001
   :satisfies: UC-3
   :rationale: Identical results on every machine and in CI.
   :verification: Inspection, Test (bazel test //:hermeticity)

   All builds shall be hermetic: every tool is fetched and pinned by Bazel;
   nothing is taken from the host.

.. req:: Minimal prerequisites
   :id: REQ-BLD-002
   :satisfies: UC-3
   :rationale: Nothing to install or keep up to date by hand.
   :verification: Demonstration

   Building and running CI shall require only Bazelisk.

.. req:: Public targets in one place
   :id: REQ-BLD-003
   :satisfies: UC-3, UC-4
   :rationale: One place shows everything a person or CI can call; the
      documentation cannot drift from what actually exists.
   :verification: Test (bazel test //:docs.check)

   Every target a person or CI calls shall be public: declared with
   ``public()`` in the root ``BUILD.bazel`` (the template's) or
   ``project.bzl`` (the project's) and called as ``//:<name>``. All other
   targets shall be private, in a fixed place. ``README.md``, ``CLAUDE.md``
   and the specification shall show the public targets as generated from
   these files.

.. req:: No network in actions
   :id: REQ-BLD-004
   :satisfies: UC-3
   :rationale: A build that downloads while it runs depends on what the
      network serves at that moment; pinned downloads are fetched once and
      cached.
   :verification: Test (bazel test //:hermeticity)

   Build actions and tests shall have no network access; downloads shall
   happen only when Bazel fetches external repositories.

.. req:: Reproducible outputs
   :id: REQ-BLD-005
   :satisfies: UC-3, UC-4
   :rationale: Identical results everywhere, and Bazel's cache can reuse an
      output and everything built from it only when the same inputs give the
      same bytes.
   :verification: Test (bazel test //:hermeticity)

   Building the same inputs twice shall produce byte-identical outputs.

.. test:: The build is hermetic
   :id: TEST-HERMETICITY
   :verifies: REQ-BLD-001, REQ-BLD-004, REQ-BLD-005

   ``bazel test //:hermeticity``, part of ``//:ci``: checks the ``.bazelrc``,
   BUILD, ``.bzl``, ``MODULE`` and lock files against the hermeticity rules,
   checks that no action of ``//:ci`` runs the host shell or leaves the
   sandbox, that a test in the sandbox has no network, and that every public
   build output, built a second time in its own output directory, is
   byte-identical.

Specification
-------------

.. req:: Specification outputs
   :id: REQ-SPC-001
   :satisfies: UC-3
   :rationale: Concepts are versioned text, readable on screen and paper.
   :verification: Test

   Every repository shall have a specification in reStructuredText with
   PlantUML diagrams, built into HTML and PDF.

.. req:: Shared repository documentation
   :id: REQ-SPC-002
   :satisfies: UC-3
   :rationale: Every repository explains itself without duplicated effort.
   :verification: Inspection

   The specification shall contain a "Repository" chapter that documents the
   repository structure and tooling, maintained in the template.

.. req:: Common structure
   :id: REQ-SPC-003
   :satisfies: UC-3
   :rationale: Every idea is written down the same way, so ideas are easy to
      read, compare and pick up again.
   :verification: Inspection

   Every specification shall start with the chapters Introduction
   (Motivation, Goal, Current status), Use cases, Requirements, Design,
   Decisions, Open questions and Glossary, followed by the "Repository"
   chapter.

.. req:: Traceability
   :id: REQ-SPC-004
   :satisfies: UC-3
   :rationale: Links between use cases, requirements, decisions and tests are
      kept by a tool instead of by hand, so they stay correct.
   :verification: Test (bazel test //:traceability)

   Use cases, requirements, decisions and tests shall be linked by ID, and
   the build shall fail on a dead link, a malformed ID or a requirement that
   satisfies no use case.

Development environment
-----------------------

.. req:: Dev container
   :id: REQ-DEV-001
   :satisfies: UC-3
   :rationale: One environment for everyone.
   :verification: Demonstration

   Every repository, including the template repository, shall open in a dev
   container with all tools needed to build, view the specification, run CI
   locally and work with Claude Code.

.. req:: Persistent state
   :id: REQ-DEV-002
   :satisfies: UC-3
   :rationale: Rebuilds are cheap and lose no work.
   :verification: Demonstration

   Caches, Claude Code sessions and shell history shall survive rebuilding
   the dev container.

Continuous integration
----------------------

.. req:: CI is one Bazel target
   :id: REQ-CI-001
   :satisfies: UC-4
   :rationale: Local results predict GitHub results exactly; no paid CI is
      needed, and every check follows the hermetic build rules.
   :verification: Test (bazel test //:docs.check checks ci.yml)

   CI shall be a single Bazel target, ``bazel test //:ci``, run unchanged
   locally and on GitHub. It shall pass when every public target builds and
   every public test passes. The CI workflow shall do nothing besides
   setting up Bazel and running it.

.. req:: Only what changed is rebuilt
   :id: REQ-CI-002
   :satisfies: UC-4
   :rationale: Fast feedback for changes that do not touch, for example, the
      specification.
   :verification: Demonstration

   CI shall rebuild and retest only what a change affects, decided by
   Bazel's dependency graph and cache, not by a hand-kept list of paths.

.. req:: Elected GitHub runs
   :id: REQ-CI-004
   :satisfies: UC-4
   :rationale: Local CI costs nothing; GitHub minutes are spent only where
      the owner decides they are worth it.
   :verification: Test

   On GitHub, CI shall run only when the repository owner elected it, by
   default not at all.

.. req:: CI before every push
   :id: REQ-CI-005
   :satisfies: UC-4
   :rationale: A broken change is caught locally, at no cost, before it
      reaches GitHub.
   :verification: Demonstration

   A git pre-push hook shall run ``bazel test //:ci`` and stop the push when
   it fails. The dev container shall activate it.

.. req:: One command for all lints
   :id: REQ-CI-006
   :satisfies: UC-4
   :rationale: One command answers "is the code clean?", and a project's own
      linter joins it without a template change.
   :verification: Test (bazel test //:lint)

   ``bazel test //:lint`` shall run every lint and ``bazel run //:format``
   every formatter; each file type shall have one public test
   ``lint.<type>`` and, where its tools can fix, one public run target
   ``format.<type>``.

Updates
-------

.. req:: Update from the template
   :id: REQ-UPD-001
   :satisfies: UC-5
   :rationale: Template improvements reach existing ideas.
   :verification: Test

   A repository shall be updatable to the latest template, keeping its own
   changes, without installing tools.

.. req:: Template uses itself
   :id: REQ-UPD-002
   :satisfies: UC-6
   :rationale: The template gets the same tooling it provides, and its
      tooling is exercised on every change.
   :verification: Test

   The template repository shall be generated from its own template, and CI
   shall fail when it is out of sync.

.. req:: Project extension points
   :id: REQ-UPD-003
   :satisfies: UC-5
   :rationale: Template updates merge without conflicts, and template files
      stay free of project content.
   :verification: Test (a rendered example uses every extension point and
      is updated)

   A repository shall extend the build and CI with its own public targets,
   module dependencies, Bazel flags, Python packages, CI checks and
   specification inputs without changing a template-owned file. A template
   update shall not change these project-owned files.

.. test:: Extension points survive a template update
   :id: TEST-EXTENSION-POINTS
   :verifies: REQ-UPD-003

   ``tests/extension_points/run.sh``, run by the ``test`` job of
   ``template.yml``: renders an example, uses every extension point
   (fixture in ``tests/extension_points/fixture/``), builds and tests it,
   then updates it to a template change that touches the hooks and the
   template's copies of the project files. It fails if the template change
   does not arrive, a project file changes, a conflict remains, or the
   example no longer builds and passes its tests.

AI assistance
-------------

.. req:: Ground rules
   :id: REQ-AI-001
   :satisfies: UC-6
   :rationale: AI assistants follow the same rules as humans.
   :verification: Inspection

   Every repository shall contain a ``CLAUDE.md`` with ground rules, the
   repository's name, and a place for project-specific notes.

.. req:: Generic changes go to the template
   :id: REQ-AI-002
   :satisfies: UC-6
   :rationale: Improvements are made once and shared.
   :verification: Inspection

   Changes to generic files in a repository shall be detected and proposed
   as generic solutions for the template.

.. req:: Human-maintained specification
   :id: REQ-AI-003
   :satisfies: UC-3
   :rationale: The specification is where an idea is understood; its meaning
      must come from people.
   :verification: Inspection

   The ground rules shall let AI assistants correct language and markup,
   draw diagrams and keep references consistent in the specification, but
   not change its meaning on their own.

Overview
--------

.. needtable::
   :types: req
   :columns: id, title, satisfies, verification
   :style: table

.. req:: Manager-level communication
   :id: REQ-AI-004
   :satisfies: UC-3
   :rationale: The idea owner steers; details cost attention and tokens.
   :verification: Inspection

   AI agents shall report to the owner concisely and at a medium to high
   level, ask only for decisions (each with a recommendation), and give
   details only on request. ``CLAUDE.md`` shall hold ground rules and
   pointers; the reference belongs in the specification.

.. req:: Shared agent skills
   :id: REQ-AI-005
   :satisfies: UC-3, UC-6
   :rationale: Every idea is shaped, planned, built and reviewed the same
      way, with skills that know the repository's conventions.
   :verification: Test (bazel test //:docs.check checks the skills'
      commands) and Inspection

   Every repository shall contain the same pinned set of agent skills for
   shaping ideas, planning, test-driven implementation, diagnosis and
   review, adapted to its conventions: the glossary and decisions in the
   specification, tests as Bazel targets traced to requirements, GitHub as
   issue tracker.

