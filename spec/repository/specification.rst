Specification
=============

The specification is where the idea is understood: people write it, and AI
assistants help by correcting language, drawing diagrams from the text and
keeping references consistent. It is reStructuredText with PlantUML diagrams,
built into HTML and PDF.

Structure
---------

Every repository starts with the same chapters (``spec/chapters/``). Their
content belongs to the project; the structure comes from the template.

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Chapter
     - Content
   * - Introduction
     - *Motivation*: why the idea exists. *Goal*: what it shall achieve.
       *Current status*: where the project stands, as free text.
   * - Use cases
     - *Actors*, an *overview* diagram, then one use case per section: actor,
       goal and a short story.
   * - Requirements
     - What the solution must do, each traced to the use cases it satisfies.
   * - Design
     - How the solution works; structured as the idea needs it.
   * - Decisions
     - Design decisions as short records: context, decision, alternatives,
       consequences.
   * - Open questions
     - Unresolved points and a list of all ``todo`` items.
   * - Glossary
     - Terms used in the specification.
   * - Repository
     - This chapter, maintained in the template.

Traceability
------------

Use cases, requirements, decisions and tests are *needs*
(`sphinx-needs <https://sphinx-needs.readthedocs.io>`_): objects with a fixed
ID that link to each other. The links are written once, on the need that
points; the other direction is shown automatically. There is no hand-written
trace table.

.. uml:: diagrams/trace_model.puml
   :caption: Need types and their links
   :align: center

.. list-table::
   :header-rows: 1
   :widths: 20 20 60

   * - Directive
     - ID
     - Fields and links
   * - ``.. uc::``
     - ``UC-<NAME>``
     - ``:actor:``
   * - ``.. req::``
     - ``REQ-<AREA>-<NAME>``
     - ``:satisfies:`` use cases, ``:rationale:``, ``:verification:``
   * - ``.. dec::``
     - ``DEC-<NAME>``
     - ``:status:``, ``:affects:`` requirements or use cases
   * - ``.. test::``
     - ``TEST-<NAME>``
     - ``:verifies:`` requirements

IDs carry meaning, not numbers: ``<NAME>`` is a few uppercase words saying
what the need is about, e.g. ``UC-CHECK-CHANGES``, ``REQ-CI-ONE-TARGET``,
``DEC-LOCAL-CI-FIRST``, ``TEST-HERMETICITY``. The ID patterns in
``spec/conf.py`` enforce the form, so the build fails on a numbered ID. IDs
are never reused.

Reference a need in text with ``:need:`REQ-CI-ONE-TARGET```; list needs with
``.. needtable::`` or draw their links with ``.. needflow::``.

Check the trace with ``bazel test //:traceability``. It reads
the private ``//spec:needs`` (all needs and links as ``needs.json``, written
by the HTML build), fails on use cases that no requirement satisfies, and lists
open ends: requirements to be verified by test that have no linked test yet,
and proposed decisions. CI runs it with every build.

The build, and with it the test, fails when

* a need has no ID, or an ID that does not match its type's pattern,
* a link points to a need that does not exist, or to a need of the wrong type,
* a requirement satisfies no use case.

The need types, fields, links and checks are configured in ``spec/conf.py``.
``tools/sphinx/needs_compat.py`` keeps the output reproducible and renders
needs as plain blocks in the PDF.
