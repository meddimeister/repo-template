.. Generated from spec/ontology.yaml by `bazel run //:ontology`; do not edit.

Ontology
========

The concepts the specification is built from and how they relate. Every other term is defined in them.

.. uml:: ../diagrams/ontology.puml
   :caption: The concepts and their relations
   :align: center

Concepts
--------

.. list-table::
   :header-rows: 1
   :widths: 20 60 20

   * - Concept
     - Meaning
     - Avoid
   * - **Actor**
     - Someone or something that wants a goal reached.
     -
   * - **Use case**
     - A goal an actor reaches with the solution, told as a short story.
     -
   * - **Requirement**
     - A statement that the solution shall, should or may do something.
     - feature, story
   * - **Decision**
     - A design choice, with its context, alternatives and consequences.
     -
   * - **Test**
     - A check that the solution does what a requirement says.
     -

Relations
---------

- Each use case is pursued by exactly one actor.
- Each requirement satisfies one or more use cases.
- Each decision affects zero or more requirements.
- Each test verifies one or more requirements.

Rules
-----

#. An ID says in a few words what the need is about, never a number, and is never reused.
#. A link is written once, on the need that points; the other direction is shown, never written.
#. Every requirement is verified by at least one test, or the trace shows it open.

Attributes
----------

- **Use case:** id, title.
- **Requirement:** rationale, verification, id, title.
- **Decision:** status (proposed, accepted, superseded), id, title.
- **Test:** id, title.

Built from the concepts
-----------------------

Terms the specification uses; each is defined in the concepts and adds none.

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Term
     - Defined as
   * - **Trace**
     - The links from tests through requirements to use cases.
   * - **Open end**
     - A requirement no test verifies yet.
