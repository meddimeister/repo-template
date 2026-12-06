Introduction
============

Purpose
-------

*repo-template* makes starting a repository for a new idea fast. Every
generated repository starts with a working, hermetic build, a specification
skeleton, a dev container, CI that also runs locally, and ground rules for
working with AI assistants. Generic improvements are made once, in the
template, and flow into every repository.

This specification defines the template's behavior. The template repository
is itself generated from the template, so the "Repository" chapter describes
its structure as well.

Scope
-----

**In scope**

* Creating repositories, on GitHub or locally.
* The generic parts every repository shares: build system, specification
  tooling, dev container, CI, AI ground rules.
* Keeping repositories up to date with the template.

**Out of scope**

* The content of individual ideas.
* Hosting or paid CI infrastructure.

Conventions
-----------

Requirements use the keywords *shall* (mandatory), *should* (recommended) and
*may* (optional). Every requirement has a stable identifier of the form
``REQ-<area>-<number>`` that must never be reused.
