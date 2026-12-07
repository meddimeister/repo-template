Introduction
============

Motivation
----------

Every new idea needs the same groundwork before the actual thinking can
start: a build, a place to write the concept down, a development environment,
CI and rules for working with AI assistants. Setting this up by hand for each
idea costs time, and the setups drift apart, so an improvement made for one
idea never reaches the others.

The specification deserves particular care: it is where an idea is
understood. People write it; AI assistants help with language, diagrams and
consistency.

Goal
----

*repo-template* makes starting a repository for a new idea fast. Every
generated repository starts with a working, hermetic build, a specification
with a common structure and traceability, a dev container, CI that also runs
locally, and ground rules for working with AI assistants. Generic
improvements are made once, in the template, and flow into every repository.

The content of individual ideas, and hosting or paid CI infrastructure, are
not part of it.

This specification defines the template's behavior. The template repository
is itself generated from the template, so the "Repository" chapter describes
its structure as well.

Current status
--------------

Usable. Repositories can be created on GitHub or locally; build,
specification (HTML and PDF), dev container, local CI and template updates
work, and the template repository is an instance of itself.

In progress: the structure of the specification and its traceability with
sphinx-needs (:need:`DEC-CHAPTER-STRUCTURE`, :need:`DEC-SPHINX-NEEDS`). Next: linking code and tests
to requirements (OQ-5).
