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

Rust quality process
--------------------

The Rust quality process is an optional part of the template for
repositories with Rust code. It enshrines an automotive-grade quality bar in
CI so that code written by AI assistants is held to it on every change. It
is not an ISO 26262 process, but is meant to make one a small step.

Definitions used below (see the glossary): a **unit** is one Rust source
file; a **multi-unit** is several units of one component working together; a
**component** is one Rust crate; **integration** is several components, or a
built program, working together. A **design item** is the description of a
component or unit in the specification.

.. req:: Opt-in
   :id: REQ-RUST-OPT-IN
   :satisfies: UC-RUST-QUALITY, UC-UPDATE-FROM-TEMPLATE
   :rationale: Most ideas have no Rust code; they shall not carry its
      toolchain, checks or rules.
   :verification: Test (template CI renders with and without Rust)

   The Rust quality process shall be a copier answer, off by default. When
   off, a repository shall contain no Rust toolchain, rules, checks or
   documentation. It shall be possible to switch it on later with
   ``copier update`` without losing the project's own content.

.. req:: Design items for components and units
   :id: REQ-RUST-DESIGN-ITEMS
   :satisfies: UC-RUST-QUALITY
   :rationale: A unit is only reviewable and testable against a written
      description of what it shall do.
   :verification: Test (bazel test //:traceability)

   The specification shall describe every component and every unit as a
   design item with a stable ID. A unit's design item shall name the
   component it belongs to; a component's design item shall name the
   requirements it satisfies. Every Rust crate shall have a component design
   item and all Rust code outside tests shall belong to a unit design item,
   and every design item shall have its crate or code.

.. req:: Units named in the code
   :id: REQ-RUST-UNIT-IN-CODE
   :satisfies: UC-RUST-QUALITY
   :rationale: The boundary of a unit is a design choice, not an accident of
      file layout; a comment in the code states it where reviewers and tools
      see it, which makes traceability, complexity limits and unit tests
      unambiguous.
   :verification: Test

   Comments in the code shall state which unit each piece of code belongs
   to, by the unit's design item ID: a file's module documentation for the
   whole file, an item's documentation for that item and its contents. The
   nearest such comment is the trace link from the implementation to the
   design. A file may hold several units and a unit may span several files;
   by default a file is one unit. CI shall fail on code outside tests that
   belongs to no unit.

.. req:: Test levels
   :id: REQ-RUST-TEST-LEVELS
   :satisfies: UC-RUST-QUALITY
   :rationale: Each level finds a different kind of fault; mixing them hides
      which kind is untested.
   :verification: Test

   Every Rust test shall belong to exactly one of four levels and declare
   it:

   - *unit*: one unit in isolation, next to its code;
   - *multi-unit*: several units of one component through their internal
     interfaces;
   - *component*: one component through its public API only;
   - *integration*: several components or a built program together.

   CI shall run each level separately and report on each.

.. req:: Tests trace to what they verify
   :id: REQ-RUST-TEST-TRACE
   :satisfies: UC-RUST-QUALITY
   :rationale: Full traceability: from every requirement down to the code and
      back up from every test.
   :verification: Test (bazel test //:traceability)

   Every Rust test shall name what it verifies: a unit test the design item
   of a unit implemented in its file, a multi-unit or component test a component's design item, an
   integration test a requirement. CI shall fail on a design item without a
   test at its level, on a test without a link, and on a link to an unknown
   ID.

.. req:: Complexity limits
   :id: REQ-RUST-COMPLEXITY
   :satisfies: UC-RUST-QUALITY
   :rationale: Small, simple units are understandable, testable and
      reviewable by people and agents alike.
   :verification: Test

   CI shall measure the complexity of every function and of every unit and
   fail when one exceeds its limit. By default a function's cyclomatic
   complexity shall not exceed 10; a unit's summed cyclomatic complexity
   shall not exceed 50 and its code 400 lines. A project may set stricter
   limits.

.. req:: Safety analysis
   :id: REQ-RUST-SAFETY-ANALYSIS
   :satisfies: UC-RUST-QUALITY
   :rationale: Tests show what the code does; the analysis shows that what
      can go wrong was thought through and handled.
   :verification: Test (bazel test //:traceability) and Inspection

   The specification shall analyze the failure modes of every component and
   unit as traceable items, each linked to the design item it affects. Each
   failure mode shall be closed in one of two ways:

   - a mitigation linked to the failure mode, implemented by code that traces
     to the mitigation and verified by tests that trace to it; or
   - an argument linked to the unit that it is simple enough to be fully
     verified by its unit tests, valid only while the unit stays within a
     stricter low-complexity limit (by default 5 per function).

   CI shall fail on a component or unit without a failure-mode analysis, on
   an open failure mode, on a mitigation without implementing code or
   passing tests, and on an argument for a unit above the limit.

.. req:: Cybersecurity analysis
   :id: REQ-RUST-SECURITY-ANALYSIS
   :satisfies: UC-RUST-QUALITY
   :rationale: Attack vectors are only covered if every category is
      considered explicitly for every component.
   :verification: Test (bazel test //:traceability) and Inspection

   The specification shall analyze, for every component, each attack vector
   category of a fixed catalogue (at least spoofing, tampering, repudiation,
   information disclosure, denial of service, elevation of privilege,
   malicious input and dependency supply chain) as traceable threats, each
   linked to the component and its attack vector category. Each threat
   shall be closed by a control linked to the threat, implemented by code
   that traces to the control and verified by tests that trace to it, or by
   an argument that it does not apply. CI shall fail on a missing category,
   on an open threat, and on a control without implementing code or passing
   tests.

.. req:: API documentation
   :id: REQ-RUST-API-DOCS
   :satisfies: UC-RUST-QUALITY
   :rationale: Documentation comments are where the design meets the code;
      generated, they are the API reference.
   :verification: Test

   Every Rust item, public or private, shall have a documentation comment.
   A public target shall build the API documentation from them, and CI shall
   fail on a missing comment or a broken documentation link.

.. req:: Coverage per test level
   :id: REQ-RUST-COVERAGE
   :satisfies: UC-RUST-QUALITY
   :rationale: Coverage per level shows which faults each level can find;
      a combined number hides untested units behind integration tests.
   :verification: Test

   CI shall measure branch coverage for each test level separately and fail
   below the level's threshold. The default threshold shall be 100 % for unit
   tests. A project may set the thresholds per level. Code shall be
   excluded from coverage only with a justification that is traced like a
   failure-mode argument.

.. req:: Static analysis
   :id: REQ-RUST-STATIC-ANALYSIS
   :satisfies: UC-RUST-QUALITY
   :rationale: Rules for safe code catch whole classes of faults before any
      test runs.
   :verification: Test

   CI shall run clippy with a strict rule set derived from the MISRA
   guidance for Rust and the Safety-Critical Rust Coding Guidelines, with
   every finding an error in a component in production. ``unsafe`` code, panicking calls and unchecked
   arithmetic shall be forbidden unless allowed at the place of use with a
   justification that traces to a safety-analysis item.

.. req:: One queryable format and a report
   :id: REQ-RUST-ONE-FORMAT
   :satisfies: UC-RUST-QUALITY
   :rationale: One model of everything (requirements, design, code, tests,
      analyses, results) answers any question with one query and makes the
      report a view of it, not a second truth.
   :verification: Test

   All trace links, analyses and results (test outcomes per level, coverage,
   complexity, static-analysis findings) shall be collected into one
   standardized, machine-readable model of the specification's traceable
   items. A public target shall generate a comprehensive quality report from
   it: traceability, open items, results per component and unit.

.. req:: Hermetic and in CI
   :id: REQ-RUST-IN-CI
   :satisfies: UC-RUST-QUALITY, UC-CHECK-CHANGES
   :rationale: The quality bar only holds if every change has to pass it.
   :verification: Test (bazel test //:ci, //:hermeticity)

   Every check of the Rust quality process shall be a hermetic Bazel test
   reached from ``//:ci``, with a pinned Rust toolchain and pinned crates.
   Projects shall add crates, components and stricter limits only through
   project-owned files.

.. req:: Quality level per component
   :id: REQ-RUST-QUALITY-LEVEL
   :satisfies: UC-RUST-QUALITY
   :rationale: Existing code comes into the process one component at a time,
      and new code may take shape first; a visible level per component keeps
      CI green on the way without lowering the bar for finished components.
   :verification: Test

   Each Rust crate shall be one component with a quality level in a file of
   its own: *development* or *production*. In development the quality
   checks shall measure and report, while building, tests, API
   documentation and formatting still fail CI; in production every check
   shall fail CI on a finding.

.. test:: The Rust quality process checks an example and rejects faults
   :id: TEST-RUST-EXAMPLE
   :verifies: REQ-RUST-OPT-IN, REQ-RUST-DESIGN-ITEMS, REQ-RUST-UNIT-IN-CODE,
      REQ-RUST-TEST-LEVELS, REQ-RUST-TEST-TRACE, REQ-RUST-COMPLEXITY,
      REQ-RUST-SAFETY-ANALYSIS, REQ-RUST-SECURITY-ANALYSIS, REQ-RUST-API-DOCS,
      REQ-RUST-COVERAGE, REQ-RUST-STATIC-ANALYSIS, REQ-RUST-ONE-FORMAT,
      REQ-RUST-IN-CI, REQ-RUST-QUALITY-LEVEL

   ``tests/rust_example/run.sh``, run by ``template.yml``: renders an example
   without Rust, switches Rust on with ``copier update``, adds a component
   with units, a program, tests at all four levels, design items and both
   analyses, and runs ``bazel test //:ci`` and ``bazel build //:rust.report``.
   It then breaks the example once per check (trace, safety, security,
   complexity, coverage) and expects each check to fail.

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

