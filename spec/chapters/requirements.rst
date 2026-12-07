Requirements
============

.. note::
   Requirements use the keywords *shall* (mandatory), *should* (recommended)
   and *may* (optional). Each has a stable ID
   ``REQ-<AREA>-<NAME>``: the area and a few uppercase words saying what it
   requires (e.g. ``REQ-CI-ONE-TARGET``), never reused. Each has a statement,
   a rationale, a verification method (Test, Inspection, Analysis,
   Demonstration) and the use cases it satisfies. Reference one with
   ``:need:`REQ-CI-ONE-TARGET```.

Generation
----------

.. req:: Create on GitHub
   :id: REQ-GEN-ON-GITHUB
   :satisfies: UC-CREATE-ON-GITHUB
   :rationale: Starting an idea takes one click.
   :verification: Demonstration

   A repository created with "Use this template" shall be initialized
   automatically, using its name and description as the template answers.

.. req:: Create locally
   :id: REQ-GEN-LOCALLY
   :satisfies: UC-CREATE-LOCALLY
   :rationale: Works without GitHub.
   :verification: Test

   A repository shall be creatable with ``copier copy`` from the template
   repository.

.. req:: Works out of the box
   :id: REQ-GEN-OUT-OF-THE-BOX
   :satisfies: UC-CREATE-ON-GITHUB, UC-CREATE-LOCALLY
   :rationale: The first commit of an idea is already green.
   :verification: Test (template CI renders and builds an example)

   A freshly generated repository shall build and pass its tests without any
   edits.

.. test:: An example renders and passes CI
   :id: TEST-EXAMPLE-PROJECT
   :verifies: REQ-GEN-LOCALLY, REQ-GEN-OUT-OF-THE-BOX

   The ``test`` job of ``template.yml``: renders an example repository with
   ``copier copy`` and runs ``bazel test //:ci`` in it, without any edits.

Build
-----

.. req:: Hermetic builds
   :id: REQ-BLD-HERMETIC
   :satisfies: UC-WORK-ON-CONCEPT
   :rationale: Identical results on every machine and in CI.
   :verification: Inspection, Test (bazel test //:hermeticity)

   All builds shall be hermetic: every tool is fetched and pinned by Bazel;
   nothing is taken from the host.

.. req:: Minimal prerequisites
   :id: REQ-BLD-PREREQUISITES
   :satisfies: UC-WORK-ON-CONCEPT
   :rationale: Nothing to install or keep up to date by hand.
   :verification: Demonstration

   Building and running CI shall require only Bazelisk.

.. req:: Public targets in one place
   :id: REQ-BLD-PUBLIC-TARGETS
   :satisfies: UC-WORK-ON-CONCEPT, UC-CHECK-CHANGES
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
   :id: REQ-BLD-NO-NETWORK
   :satisfies: UC-WORK-ON-CONCEPT
   :rationale: A build that downloads while it runs depends on what the
      network serves at that moment; pinned downloads are fetched once and
      cached.
   :verification: Test (bazel test //:hermeticity)

   Build actions and tests shall have no network access; downloads shall
   happen only when Bazel fetches external repositories.

.. req:: Reproducible outputs
   :id: REQ-BLD-REPRODUCIBLE
   :satisfies: UC-WORK-ON-CONCEPT, UC-CHECK-CHANGES
   :rationale: Identical results everywhere, and Bazel's cache can reuse an
      output and everything built from it only when the same inputs give the
      same bytes.
   :verification: Test (bazel test //:hermeticity)

   Building the same inputs twice shall produce byte-identical outputs.

.. test:: The build is hermetic
   :id: TEST-HERMETICITY
   :verifies: REQ-BLD-HERMETIC, REQ-BLD-NO-NETWORK, REQ-BLD-REPRODUCIBLE

   ``bazel test //:hermeticity``, part of ``//:ci``: checks the ``.bazelrc``,
   BUILD, ``.bzl``, ``MODULE`` and lock files against the hermeticity rules,
   checks that no action of ``//:ci`` runs the host shell or leaves the
   sandbox, that a test in the sandbox has no network and sees empty host
   configuration and data folders, and that every public
   build output, built a second time in its own output directory, is
   byte-identical.

Specification
-------------

.. req:: Specification outputs
   :id: REQ-SPC-OUTPUTS
   :satisfies: UC-WORK-ON-CONCEPT
   :rationale: Concepts are versioned text, readable on screen and paper.
   :verification: Test

   Every repository shall have a specification in reStructuredText with
   PlantUML diagrams, built into HTML and PDF.

.. req:: Shared repository documentation
   :id: REQ-SPC-REPO-DOCS
   :satisfies: UC-WORK-ON-CONCEPT
   :rationale: Every repository explains itself without duplicated effort.
   :verification: Inspection

   The specification shall contain a "Repository" chapter that documents the
   repository structure and tooling, maintained in the template.

.. req:: Common structure
   :id: REQ-SPC-STRUCTURE
   :satisfies: UC-WORK-ON-CONCEPT
   :rationale: Every idea is written down the same way, so ideas are easy to
      read, compare and pick up again.
   :verification: Inspection

   Every specification shall start with the chapters Introduction
   (Motivation, Goal, Current status), Use cases, Requirements, Design,
   Decisions, Open questions and Glossary, followed by the "Repository"
   chapter.

.. req:: Traceability
   :id: REQ-SPC-TRACEABILITY
   :satisfies: UC-WORK-ON-CONCEPT
   :rationale: Links between use cases, requirements, decisions and tests are
      kept by a tool instead of by hand, so they stay correct.
   :verification: Test (bazel test //:traceability)

   Use cases, requirements, decisions and tests shall be linked by ID, and
   the build shall fail on a dead link, a malformed ID or a requirement that
   satisfies no use case.

.. test:: The specification builds
   :id: TEST-SPEC-BUILDS
   :verifies: REQ-SPC-OUTPUTS

   ``bazel test //:ci`` builds ``//:spec`` (HTML) and ``//:spec.pdf`` with
   the diagrams; a Sphinx warning fails the build.

.. test:: The trace is complete
   :id: TEST-TRACEABILITY
   :verifies: REQ-SPC-TRACEABILITY

   ``bazel test //:traceability`` and the spec build: fail on a dead link, a
   malformed ID or a requirement that satisfies no use case.

Development environment
-----------------------

.. req:: Dev container
   :id: REQ-DEV-CONTAINER
   :satisfies: UC-WORK-ON-CONCEPT
   :rationale: One environment for everyone.
   :verification: Demonstration

   Every repository, including the template repository, shall open in a dev
   container with all tools needed to build, view the specification, run CI
   locally and work with Claude Code.

.. req:: Persistent state
   :id: REQ-DEV-PERSISTENT-STATE
   :satisfies: UC-WORK-ON-CONCEPT
   :rationale: Rebuilds are cheap and lose no work.
   :verification: Demonstration

   Caches, Claude Code sessions and shell history shall survive rebuilding
   the dev container.

.. req:: x86_64 and aarch64 parity
   :id: REQ-DEV-ARCH-PARITY
   :satisfies: UC-WORK-ON-CONCEPT, UC-CHECK-CHANGES
   :rationale: Developers work on Intel/AMD and ARM machines alike (e.g.
      Apple silicon); an idea must not depend on which one its author owns.
   :verification: Test (template CI on both architectures)

   Every repository shall work the same on development hosts with x86_64
   and aarch64 processors: the dev container, the build, CI and every tool
   shall work on both. Every platform-specific download shall be pinned for
   both architectures.

.. test:: The template works on both architectures
   :id: TEST-ARCH-PARITY
   :verifies: REQ-DEV-ARCH-PARITY

   The ``test`` job of ``template.yml`` runs on an x86_64 and an aarch64
   GitHub runner: on each it renders an example repository and runs
   ``bazel test //:ci`` in it.

.. req:: One way for secrets
   :id: REQ-DEV-SECRETS
   :satisfies: UC-WORK-ON-CONCEPT, UC-CHECK-CHANGES
   :rationale: One encrypted, versioned place for credentials replaces
      separate setups per environment, and keeps agents' access deliberate.
   :verification: Inspection

   Credentials shall reach the dev container, CI and AI agents through one
   encrypted, versioned configuration; they shall never reach Bazel actions,
   and agents shall use them only through a channel that limits which
   secrets they reach.

Continuous integration
----------------------

.. req:: CI is one Bazel target
   :id: REQ-CI-ONE-TARGET
   :satisfies: UC-CHECK-CHANGES
   :rationale: Local results predict GitHub results exactly; no paid CI is
      needed, and every check follows the hermetic build rules.
   :verification: Test (bazel test //:docs.check checks ci.yml)

   CI shall be a single Bazel target, ``bazel test //:ci``, run unchanged
   locally and on GitHub. It shall pass when every public target builds and
   every public test passes. The CI workflow shall do nothing besides
   setting up Bazel and running it.

.. req:: Only what changed is rebuilt
   :id: REQ-CI-INCREMENTAL
   :satisfies: UC-CHECK-CHANGES
   :rationale: Fast feedback for changes that do not touch, for example, the
      specification.
   :verification: Demonstration

   CI shall rebuild and retest only what a change affects, decided by
   Bazel's dependency graph and cache, not by a hand-kept list of paths.

.. req:: Elected GitHub runs
   :id: REQ-CI-ELECTED-RUNS
   :satisfies: UC-CHECK-CHANGES
   :rationale: Local CI costs nothing; GitHub minutes are spent only where
      the owner decides they are worth it.
   :verification: Test

   On GitHub, CI shall run only when the repository owner elected it, by
   default not at all.

.. req:: CI before every push
   :id: REQ-CI-PRE-PUSH
   :satisfies: UC-CHECK-CHANGES
   :rationale: A broken change is caught locally, at no cost, before it
      reaches GitHub.
   :verification: Demonstration

   A git pre-push hook shall run ``bazel test //:ci`` and stop the push when
   it fails. The dev container shall activate it.

.. req:: One command for all lints
   :id: REQ-CI-LINT-FORMAT
   :satisfies: UC-CHECK-CHANGES
   :rationale: One command answers "is the code clean?", and a project's own
      linter joins it without a template change.
   :verification: Test (bazel test //:lint)

   ``bazel test //:lint`` shall run every lint and ``bazel run //:format``
   every formatter; each file type shall have one public test
   ``lint.<type>`` and, where its tools can fix, one public run target
   ``format.<type>``.

.. test:: The documentation and CI match the sources
   :id: TEST-DOCS-CHECK
   :verifies: REQ-BLD-PUBLIC-TARGETS, REQ-CI-ONE-TARGET, REQ-CI-ELECTED-RUNS, REQ-AI-SKILLS

   ``bazel test //:docs.check``: the docs and skills show the current public
   targets and call no private target; every job of ``ci.yml`` runs only when
   elected (``vars.CI_JOBS``) and does nothing but run ``bazel test //:ci``.

.. test:: Every lint runs in one command
   :id: TEST-LINT
   :verifies: REQ-CI-LINT-FORMAT

   ``bazel test //:lint`` runs every ``lint.<type>``; the extension points
   test (:need:`TEST-EXTENSION-POINTS`) adds a project linter and checks that
   ``//:lint`` and ``//:format`` pick it up.

Updates
-------

.. req:: Update from the template
   :id: REQ-UPD-FROM-TEMPLATE
   :satisfies: UC-UPDATE-FROM-TEMPLATE
   :rationale: Template improvements reach existing ideas.
   :verification: Test

   A repository shall be updatable to the latest template, keeping its own
   changes, without installing tools.

.. req:: Template uses itself
   :id: REQ-UPD-SELF-HOSTED
   :satisfies: UC-EVOLVE-TEMPLATE
   :rationale: The template gets the same tooling it provides, and its
      tooling is exercised on every change.
   :verification: Test

   The template repository shall be generated from its own template, and CI
   shall fail when it is out of sync.

.. req:: Project extension points
   :id: REQ-UPD-EXTENSION-POINTS
   :satisfies: UC-UPDATE-FROM-TEMPLATE
   :rationale: Template updates merge without conflicts, and template files
      stay free of project content.
   :verification: Test (a rendered example uses every extension point and
      is updated)

   A repository shall extend the build and CI with its own public targets,
   module dependencies, Bazel flags, Python packages, CI checks, lints,
   formatters, file types and specification inputs without changing a
   template-owned file, using the template's functionality only through its
   stable API (``//tools/api``). A template update shall not change these
   project-owned files.

.. test:: Extension points survive a template update
   :id: TEST-EXTENSION-POINTS
   :verifies: REQ-UPD-EXTENSION-POINTS, REQ-UPD-FROM-TEMPLATE

   ``tests/extension_points/run.sh``, run by the ``test`` job of
   ``template.yml``: renders an example, uses every extension point
   (fixture in ``tests/extension_points/fixture/``), builds and tests it,
   then updates it to a template change that touches the hooks and the
   template's copies of the project files. It fails if the template change
   does not arrive, a project file changes, a conflict remains, or the
   example no longer builds and passes its tests.

.. test:: The root is in sync with the template
   :id: TEST-ROOT-IN-SYNC
   :verifies: REQ-UPD-SELF-HOSTED

   The ``test`` job of ``template.yml``: updates the root from its own
   ``template/`` and fails if anything changes.

AI assistance
-------------

.. req:: Ground rules
   :id: REQ-AI-GROUND-RULES
   :satisfies: UC-EVOLVE-TEMPLATE
   :rationale: AI assistants follow the same rules as humans.
   :verification: Inspection

   Every repository shall contain a ``CLAUDE.md`` with ground rules, the
   repository's name, and a place for project-specific notes.

.. req:: Generic changes go to the template
   :id: REQ-AI-GENERIC-TO-TEMPLATE
   :satisfies: UC-EVOLVE-TEMPLATE
   :rationale: Improvements are made once and shared.
   :verification: Inspection

   Changes to generic files in a repository shall be detected and proposed
   as generic solutions for the template.

.. req:: Human-maintained specification
   :id: REQ-AI-HUMAN-SPEC
   :satisfies: UC-WORK-ON-CONCEPT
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
   :id: REQ-AI-MANAGER-LEVEL
   :satisfies: UC-WORK-ON-CONCEPT
   :rationale: The idea owner steers; details cost attention and tokens.
   :verification: Inspection

   AI agents shall report to the owner short and outcome first: what is now
   true, then only the decisions (each with a recommendation) and blockers
   that need the owner, in about 100 words. They shall give details only on
   request. ``CLAUDE.md`` shall hold ground rules and
   pointers; the reference belongs in the specification.

.. req:: Shared agent skills
   :id: REQ-AI-SKILLS
   :satisfies: UC-WORK-ON-CONCEPT, UC-EVOLVE-TEMPLATE
   :rationale: Every idea is shaped, planned, built and reviewed the same
      way, with skills that know the repository's conventions.
   :verification: Test (bazel test //:docs.check checks the skills'
      commands) and Inspection

   Every repository shall contain the same pinned set of agent skills for
   shaping ideas, planning, test-driven implementation, diagnosis and
   review, adapted to its conventions: the glossary and decisions in the
   specification, tests as Bazel targets traced to requirements, GitHub as
   issue tracker.

.. req:: Spec and code stay consistent
   :id: REQ-AI-SPEC-CODE-SYNC
   :satisfies: UC-WORK-ON-CONCEPT
   :rationale: The specification is only worth reading if it describes what
      the code does.
   :verification: Inspection

   When AI agents change code, they shall check the specification against
   the change and update it, propose the change to the owner, or state that
   it is unaffected; a hook shall stop an agent that changed code but not
   the specification until it has done so.

