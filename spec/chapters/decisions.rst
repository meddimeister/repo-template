Decisions
=========

.. note::
   One entry per design decision, in the order they were made: the context
   that called for it, the decision itself, the alternatives considered and
   its consequences. Each has a stable ID ``DEC-<number>``, a status
   (*proposed*, *accepted*, *superseded*) and links to the requirements or use
   cases it affects. A superseded decision stays; the new one says which it
   replaces.

.. dec:: Common chapter structure for every idea
   :id: DEC-001
   :status: accepted
   :affects: REQ-SPC-003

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
   :id: DEC-002
   :status: accepted
   :affects: REQ-SPC-004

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
