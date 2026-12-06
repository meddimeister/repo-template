Requirements
============

.. note::
   Each requirement has an ID, a statement, a rationale and a verification
   method (Test, Inspection, Analysis, Demonstration). Reference one with
   ``:ref:`REQ-GEN-001```.

Generation
----------

.. _REQ-GEN-001:

REQ-GEN-001 — Create on GitHub
   :Statement: A repository created with "Use this template" shall be
      initialized automatically, using its name and description as the
      template answers.
   :Rationale: Starting an idea takes one click.
   :Verification: Demonstration

.. _REQ-GEN-002:

REQ-GEN-002 — Create locally
   :Statement: A repository shall be creatable with ``copier copy`` from the
      template repository.
   :Rationale: Works without GitHub.
   :Verification: Test

.. _REQ-GEN-003:

REQ-GEN-003 — Works out of the box
   :Statement: A freshly generated repository shall build and pass its tests
      without any edits.
   :Rationale: The first commit of an idea is already green.
   :Verification: Test (template CI renders and builds an example)

Build
-----

.. _REQ-BLD-001:

REQ-BLD-001 — Hermetic builds
   :Statement: All builds shall be hermetic: every tool is fetched and
      pinned by Bazel; nothing is taken from the host.
   :Rationale: Identical results on every machine and in CI.
   :Verification: Inspection, Test

.. _REQ-BLD-002:

REQ-BLD-002 — Minimal prerequisites
   :Statement: Building shall require only Bazelisk; running CI locally shall
      additionally require only Docker.
   :Rationale: Nothing to install or keep up to date by hand.
   :Verification: Demonstration

Specification
-------------

.. _REQ-SPC-001:

REQ-SPC-001 — Specification outputs
   :Statement: Every repository shall have a specification in
      reStructuredText with PlantUML diagrams, built into HTML and PDF.
   :Rationale: Concepts are versioned text, readable on screen and paper.
   :Verification: Test

.. _REQ-SPC-002:

REQ-SPC-002 — Shared repository documentation
   :Statement: The specification shall contain a "Repository" chapter that
      documents the repository structure and tooling, maintained in the
      template.
   :Rationale: Every repository explains itself without duplicated effort.
   :Verification: Inspection

Development environment
-----------------------

.. _REQ-DEV-001:

REQ-DEV-001 — Dev container
   :Statement: Every repository, including the template repository, shall
      open in a dev container with all tools needed to build, view the
      specification, run CI locally and work with Claude Code.
   :Rationale: One environment for everyone.
   :Verification: Demonstration

.. _REQ-DEV-002:

REQ-DEV-002 — Persistent state
   :Statement: Caches, Claude Code sessions and shell history shall survive
      rebuilding the dev container.
   :Rationale: Rebuilds are cheap and lose no work.
   :Verification: Demonstration

Continuous integration
----------------------

.. _REQ-CI-001:

REQ-CI-001 — One workflow, two runners
   :Statement: CI shall be defined once in GitHub Actions format and run both
      on GitHub and locally.
   :Rationale: Local results predict GitHub results; no paid CI is needed.
   :Verification: Test

.. _REQ-CI-002:

REQ-CI-002 — Spec only when changed
   :Statement: CI shall build the specification only when its inputs changed.
   :Rationale: Faster feedback for changes that do not touch the spec.
   :Verification: Test

.. _REQ-CI-003:

REQ-CI-003 — Background runs
   :Statement: Local CI shall run in the background and report its status on
      request.
   :Rationale: Work continues while CI runs.
   :Verification: Demonstration

Updates
-------

.. _REQ-UPD-001:

REQ-UPD-001 — Update from the template
   :Statement: A repository shall be updatable to the latest template,
      keeping its own changes, without installing tools.
   :Rationale: Template improvements reach existing ideas.
   :Verification: Test

.. _REQ-UPD-002:

REQ-UPD-002 — Template uses itself
   :Statement: The template repository shall be generated from its own
      template, and CI shall fail when it is out of sync.
   :Rationale: The template gets the same tooling it provides, and its
      tooling is exercised on every change.
   :Verification: Test

AI assistance
-------------

.. _REQ-AI-001:

REQ-AI-001 — Ground rules
   :Statement: Every repository shall contain a ``CLAUDE.md`` with ground
      rules, the repository's name, and a place for project-specific notes.
   :Rationale: AI assistants follow the same rules as humans.
   :Verification: Inspection

.. _REQ-AI-002:

REQ-AI-002 — Generic changes go to the template
   :Statement: Changes to generic files in a repository shall be detected
      and proposed as generic solutions for the template.
   :Rationale: Improvements are made once and shared.
   :Verification: Inspection

Traceability
------------

.. list-table:: Use case to requirement trace
   :header-rows: 1
   :widths: 15 85

   * - Use case
     - Requirements
   * - UC-1
     - :ref:`REQ-GEN-001`, :ref:`REQ-GEN-003`
   * - UC-2
     - :ref:`REQ-GEN-002`, :ref:`REQ-GEN-003`
   * - UC-3
     - :ref:`REQ-SPC-001`, :ref:`REQ-SPC-002`, :ref:`REQ-DEV-001`,
       :ref:`REQ-DEV-002`, :ref:`REQ-BLD-001`, :ref:`REQ-BLD-002`
   * - UC-4
     - :ref:`REQ-CI-001`, :ref:`REQ-CI-002`, :ref:`REQ-CI-003`
   * - UC-5
     - :ref:`REQ-UPD-001`
   * - UC-6
     - :ref:`REQ-UPD-002`, :ref:`REQ-AI-001`, :ref:`REQ-AI-002`
