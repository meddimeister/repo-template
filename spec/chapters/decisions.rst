Decisions
=========

.. note::
   One entry per design decision, in the order they were made: the context
   that called for it, the decision itself, the alternatives considered and
   its consequences. Each has a stable ID ``DEC-<NAME>``,
   a few uppercase words saying what was decided (e.g.
   ``DEC-LOCAL-CI-FIRST``) and never reused, a status
   (*proposed*, *accepted*, *superseded*) and links to the requirements or use
   cases it affects. A superseded decision stays; the new one says which it
   replaces.

.. dec:: Common chapter structure for every idea
   :id: DEC-CHAPTER-STRUCTURE
   :status: accepted
   :affects: REQ-SPC-STRUCTURE

   **Context.** The specification is where an idea is understood, and it is
   written by people. The first skeleton followed a classic requirements
   document (purpose and scope, stakeholders, requirements, architecture).

   **Decision.** Every specification starts with: Introduction (Motivation,
   Goal, Current status as free text), Use cases (actors, an overview diagram
   and light use cases: actor, goal, short story), Requirements, Design
   (structured freely), Decisions, Open questions and Glossary. Scope is
   dropped; stakeholders become the actors of the use cases.

   **Alternatives.** An idea-oriented order (problem, hypothesis, experiments,
   decisions, solution); structured use cases with preconditions and flows;
   additional chapters for risks or a roadmap.

   **Consequences.** All ideas read the same way. The structure is fixed in
   the template; a change to it reaches existing repositories through
   ``copier update``.

.. dec:: Traceability with sphinx-needs
   :id: DEC-SPHINX-NEEDS
   :status: accepted
   :affects: REQ-SPC-TRACEABILITY

   **Context.** Requirements were traced to use cases by a hand-written
   table, which goes stale. Tracing shall eventually cover specification,
   code and tests alike.

   **Decision.** Use cases, requirements, decisions and tests are
   sphinx-needs objects linked by ID; the build fails on gaps. The trace
   table is removed.

   **Alternatives.** OpenFastTrack: language-neutral and runs on the Bazel
   JDK, but its tags are harder to read in the specification and its report
   is separate from it.

   **Consequences.** The trace is visible in the HTML and PDF specification.
   sphinx-needs is HTML-oriented; ``tools/sphinx/needs_compat.py`` makes its
   output reproducible and printable with typsphinx. Linking code and tests
   is still open (OQ-5).

.. dec:: Local CI first, elected jobs on GitHub
   :id: DEC-LOCAL-CI-FIRST
   :status: superseded
   :affects: REQ-CI-ELECTED-RUNS

   **Context.** CI ran on GitHub on every push and pull request. For private
   repositories each job costs minutes, billed per started minute, while the
   same workflow already runs locally at no cost.

   **Decision.** Local CI is the default. On GitHub every job is gated: on
   push and pull request it runs when the repository variable ``CI_JOBS``
   lists it (or is ``all``); started by hand, the jobs ticked in the form
   run. The local runner sets ``CI_JOBS=all``. In ``template.yml`` only the
   initialization of a new repository runs unasked (its first run); the
   template checks run when ``CI_JOBS`` lists ``template``.

   **Alternatives.** Drop the automatic triggers and run GitHub CI only by
   hand: simpler, but no way to opt a repository into checks on every push.
   Editing the workflow per repository: diverges from the template.

   **Consequences.** A new repository spends nothing on GitHub and shows no
   status checks until jobs are elected. Every new job needs the same
   condition.

.. dec:: Public targets in the root BUILD.bazel, rendered into the docs
   :id: DEC-PUBLIC-TARGETS
   :status: accepted
   :affects: REQ-BLD-PUBLIC-TARGETS

   **Context.** Commands were spread over packages (``//tools/ci:local``,
   ``//third_party/python:requirements.update``, ``//traceability``) and
   repeated by hand in README, CLAUDE.md and the specification, where they
   drifted; the CI pipeline was described by hand as well. A label of the
   form ``//x`` needs a folder ``x/`` of its own, which would add folders
   that only hold aliases.

   **Decision.** Every target a person or CI calls is public: declared with
   ``public()`` in the root ``BUILD.bazel`` and called as ``//:<name>``. All
   other targets are private, in ``tools/<tool>/``, ``third_party/<lang>/``
   or ``spec/``, and visible to the root package only. The public targets
   and the CI pipeline (jobs, steps and the public targets they run, read
   from ``ci.yml``) are rendered into README.md and CLAUDE.md
   (``bazel run //:docs``) and into the specification at build time;
   ``bazel test //:docs.check`` fails when they differ from the sources or a
   document or ``ci.yml`` calls a private target.

   **Alternatives.** Top-level folders per public target (``//ci``,
   ``//traceability``): shorter labels, but many folders. Slash names such as
   ``//:spec/pdf``: Bazel rejects them when the first part is a package, so
   names use dots (``//:spec.pdf``). Documentation by hand: no tool keeps it
   consistent.

   **Consequences.** Labels carry a colon (``//:ci``). Public tests are
   one-test suites, as ``bazel test`` does not follow an alias to a test.
   Markdown cannot include files, so README.md and CLAUDE.md carry generated
   blocks. The Python lock check needs network and runs unsandboxed; it is
   private and no longer part of ``bazel test //...``.

.. dec:: Project extension points in files the template never changes
   :id: DEC-EXTENSION-POINTS
   :status: accepted
   :affects: REQ-UPD-EXTENSION-POINTS, REQ-BLD-PUBLIC-TARGETS

   **Context.** A project that needed its own public target, Bazel
   dependency, Bazel flag, Python package or CI job had to edit a
   template-owned file (the root ``BUILD.bazel``, ``MODULE.bazel``,
   ``.bazelrc``, the template's Python lock file, ``ci.yml``). Copier then
   merges each update three ways, which conflicts when the template changes
   nearby; a regenerated lock file conflicts almost always. A separate
   project workflow did not run locally and was not documented or checked.

   **Decision.** Each need gets one project-owned file, hooked into the
   template-owned files by a fixed mechanism: ``project.bzl`` (public
   targets, called from the root ``BUILD.bazel``), ``project.MODULE.bazel``
   (``include()``), ``project.bazelrc`` (``try-import``),
   ``third_party/python_project/`` (its own pip hub ``@project_pypi``), the
   optional ``.github/workflows/project.yml`` (run by ``//:ci`` with
   ``ci.yml``, rendered and checked like it) and the optional
   ``.github/project-spec-paths`` (added to ``SPEC_PATHS``). Copier creates
   the first ones once and skips them on updates (``_skip_if_exists``).

   **Alternatives.** Editing the template-owned files and relying on
   copier's merge: works until it conflicts. Copier's ``_exclude`` for the
   template files: the project would stop receiving template changes to
   them. A ``project/`` folder holding everything: ``//:<name>`` targets must
   be declared from the root package, and ``include()`` and ``try-import``
   name files directly, so the hooks stay the same.

   **Consequences.** Template files contain the hooks but no project
   content. The template's copies of the project files are only starting
   points: later changes to them do not reach existing repositories. So a
   template file must never start to depend on something new in a project
   file (e.g. a new symbol loaded from ``project.bzl``): existing
   repositories would break. Every
   repository carries an empty ``@project_pypi`` hub until it adds packages.
   The template offers its functionality to projects through one stable
   API, ``//tools/api``; everything else under ``tools/`` is internal and may
   change, and ``//:docs.check`` rejects project files that load it.

.. dec:: Agent skills copied into the template and adapted
   :id: DEC-SKILLS-IN-TEMPLATE
   :status: accepted
   :affects: REQ-AI-SKILLS

   **Context.** Matt Pocock's skills give agents a proven workflow (grilling
   an idea, tracer-bullet tickets, TDD, two-axis review). Out of the box
   they assume a root ``GLOSSARY.md``, ADRs in ``docs/adr/`` and a
   per-repository setup step, while these repositories keep the glossary and
   decisions in a human-maintained specification and pin everything.

   **Decision.** A subset (16 skills) is copied into the template's
   ``.claude/skills/`` at a recorded upstream commit (MIT licence kept) and
   adapted: ``CONVENTIONS.md`` maps glossary, decisions, tests, checks and
   the issue tracker onto the repository; ``code-review`` is renamed
   ``review``; parallel subagents are reduced. Skills reach every
   repository through template updates.

   **Alternatives.** The ``mattpocock-skills`` plugin: always all skills,
   updates itself (not pinned), and keeps the upstream conventions.
   Editable copies via ``npx skills`` per repository: pinned, but every
   repository diverges. Writing our own skills: no proven base.

   **Consequences.** Upstream improvements arrive only when the template is
   updated by hand (diff upstream since the recorded commit). The skills are
   template-owned; a project changes them through the template.

.. dec:: CI is one Bazel target
   :id: DEC-ONE-CI-TARGET
   :status: accepted
   :affects: REQ-CI-ONE-TARGET, REQ-CI-INCREMENTAL, REQ-CI-ELECTED-RUNS

   **Context.** CI was a GitHub Actions workflow with several jobs, each
   running Bazel commands, run locally with act in Docker by a background
   runner. Change detection was a hand-kept list of paths (``SPEC_PATHS``)
   duplicating Bazel's dependency graph, and the workflow, the runner and
   the pipeline rendering were the least Bazel-like, most complex part of
   the repository.

   **Decision.** CI is the test suite ``//:ci``: every public target builds,
   every public test passes. ``public_suites()`` collects the public targets
   of the root package, so new public targets join by themselves. The
   workflow has one job: check out, set up Bazel (with a persistent cache),
   ``bazel test //:ci``; ``//:docs.check`` rejects anything else. Locally CI
   is the same command, in the foreground. This replaces the rendering of
   the CI pipeline from :need:`DEC-PUBLIC-TARGETS` and the ``project.yml`` and
   ``project-spec-paths`` extension points from :need:`DEC-EXTENSION-POINTS`; the rest of
   both stays. The election of GitHub runs from
   DEC-LOCAL-CI-FIRST carries over (``CI_JOBS`` is ``ci`` or ``all``); DEC-LOCAL-CI-FIRST is
   superseded.

   **Alternatives.** Keep the multi-job workflow and act: runs the workflow
   file itself locally, but duplicates the dependency graph and needs
   Docker. A ``//:ci`` target next to the workflow jobs: two truths.

   **Consequences.** act, the background runner, Docker in the dev
   container, ``SPEC_PATHS``, the generated pipeline and the ``project.yml``
   and ``project-spec-paths`` extension points are gone; the spec artifact is
   no longer uploaded (it builds locally). A check that cannot be a hermetic
   Bazel test is not part of CI. A test counts for CI only when reachable
   from a public test. Local runs see uncommitted files; a clean-checkout
   mode is open.


.. dec:: Rust quality process is an opt-in copier answer
   :id: DEC-RUST-OPT-IN
   :status: proposed
   :affects: REQ-RUST-OPT-IN, REQ-RUST-IN-CI

   **Context.** Some idea repositories will hold Rust code that shall meet an
   automotive-grade bar; most hold none. The template shall stay one
   template.

   **Decision.** A copier question ``rust`` (default *no*) renders the Rust
   toolchain, rules, checks, need types and documentation only when *yes*.
   The checks hang off the template's stable API like every other extension;
   the project's crates, components and stricter limits live in
   project-owned files.

   **Alternatives.** A separate Rust template: two templates drift apart. Always
   render the Rust parts, inactive without Rust code: every repository
   fetches a Rust toolchain and carries rules it never uses.

   **Consequences.** Template CI renders and tests both variants. Switching it
   on later is a ``copier update`` with the answer changed; template files
   shall not depend on anything new in project-owned files.

.. dec:: Comments in the code define the units
   :id: DEC-RUST-UNIT-BY-COMMENT
   :status: proposed
   :affects: REQ-RUST-UNIT-IN-CODE, REQ-RUST-DESIGN-ITEMS, REQ-RUST-TEST-LEVELS,
      REQ-RUST-COMPLEXITY

   **Context.** Traceability, complexity limits and unit tests need a fixed
   unit boundary. In C++ one file per unit, often one class, worked well,
   but a file name says nothing about the design.

   **Decision.** A unit is the code its ``Unit:`` comments assign to it: the
   file's module documentation for the whole file, an item's documentation
   (function, type, impl block, module) for that item, the nearest comment
   winning. Usually a file is one unit; a small helper may be its own unit
   in a shared file, and a unit may span files. Unit tests name their unit
   with ``Verifies:``. A multi-unit is several units of one crate; a
   component is a crate; integration is several crates or a built program.
   Complexity, size and coverage are measured per unit from these comments.

   **Alternatives.** The file as the unit by its name alone: rigid and
   invisible in review. A function as the unit: too fine for design items
   and traceability. A crate as the unit: too coarse to review or test in
   isolation.

   **Consequences.** Every function outside tests is assigned to a unit, or
   CI fails. Big units are split into more units, each with a design item.
   Unit tests sit in the file of the unit they test.

.. dec:: Development and production quality levels per component
   :id: DEC-RUST-QUALITY-LEVELS
   :status: proposed
   :affects: REQ-RUST-QUALITY-LEVEL, REQ-RUST-STATIC-ANALYSIS, REQ-RUST-IN-CI

   **Context.** Existing Rust code (thousands of lines) cannot meet every
   check at once, and functional work goes on while it is brought in.

   **Decision.** One crate is one component; a ``quality.toml`` in its
   package sets its level. All components start in *development*: the
   checks measure and the report shows every finding, but only building,
   tests, API documentation and formatting fail. Components move to
   *production*, where every check fails, one by one.

   **Alternatives.** A pending list of files: finer, but a list of
   exceptions instead of a property of the component. Splitting existing
   crates first: a large rebuild before any benefit. Looser limits for a
   while: the bar would move for everyone.

   **Consequences.** A crate is the unit of adoption, so large crates are
   split to reach production sooner. The report shows what each component
   still lacks.

.. dec:: One trace model for spec, code and results
   :id: DEC-RUST-ONE-TRACE-MODEL
   :status: proposed
   :affects: REQ-RUST-ONE-FORMAT, REQ-RUST-TEST-TRACE, REQ-RUST-UNIT-IN-CODE,
      REQ-RUST-SAFETY-ANALYSIS, REQ-RUST-SECURITY-ANALYSIS

   **Context.** Requirements, design items, failure modes, threats, code,
   tests and their results must link into one picture that can be queried
   and reported on. OQ-5 asked how code and tests link to requirements.

   **Decision.** sphinx-needs is the one model. Design items, failure modes,
   mitigations and threats are needs in the specification. Code and tests
   carry trace links as tags in their documentation comments; a hermetic
   extractor turns them into needs. Test results, coverage, complexity and
   findings are attached to the needs they belong to. The model is exported
   as ``needs.json``, the standardized format for queries; the quality
   report and the traceability check are both views of it.

   **Alternatives.** sphinx-codelinks for code comments and
   sphinx-test-reports for results: less of our own code, but two more
   tools whose formats we do not control. A separate database or
   spreadsheet: a second truth.

   **Consequences.** One query language for everything; the report cannot
   disagree with the trace check. The extractor is template code and part of
   the stable behavior.

.. dec:: Branch coverage until MC/DC is available
   :id: DEC-RUST-BRANCH-COVERAGE
   :status: proposed
   :affects: REQ-RUST-COVERAGE

   **Context.** The strongest structural coverage is MC/DC. rustc's
   experimental MC/DC support was removed in 2025; bringing it back is a
   2026 Rust project goal. Branch coverage is available in nightly rustc
   only.

   **Decision.** Coverage is branch coverage, measured with a pinned nightly
   toolchain used only for the coverage build; everything else builds with
   the pinned stable toolchain. MC/DC becomes an option once rustc supports
   it again.

   **Alternatives.** Line coverage on stable: weaker, misses untested
   conditions. Wait for MC/DC: no coverage gate meanwhile.

   **Consequences.** Two pinned Rust toolchains; a nightly regression can
   block the coverage check until the pin moves.
