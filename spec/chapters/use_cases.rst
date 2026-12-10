Use cases
=========

Actors
------

Idea owner
   Starts repositories for new ideas quickly and works on the concept instead
   of the tooling.

AI assistant
   Works within clear, written rules and recognizes changes that belong in the
   template.

Reader
   Reads a concept as HTML or PDF without installing anything.

Overview
--------

.. uml:: ../diagrams/use_cases.puml
   :caption: Use cases
   :align: center

Create a repository on GitHub
-----------------------------

.. uc:: Create a repository on GitHub
   :id: UC-CREATE-ON-GITHUB
   :actor: Idea owner

   The idea owner clicks "Use this template". The new repository is
   initialized with its name and description and is ready to build.

Create a repository locally
---------------------------

.. uc:: Create a repository locally
   :id: UC-CREATE-LOCALLY
   :actor: Idea owner

   The idea owner generates a repository with copier from the command line.

Work on the concept
-------------------

.. uc:: Work on the concept
   :id: UC-WORK-ON-CONCEPT
   :actor: Idea owner, AI assistant, Reader

   The idea owner writes the specification in the dev container, with an AI
   assistant correcting language and drawing diagrams, and builds HTML and
   PDF for readers.

Check changes with CI
---------------------

.. uc:: Check changes with CI
   :id: UC-CHECK-CHANGES
   :actor: Idea owner

   CI runs locally at no cost, as one command and before every push. The
   idea owner elects whether it also runs on GitHub.

Update a repository from the template
-------------------------------------

.. uc:: Update a repository from the template
   :id: UC-UPDATE-FROM-TEMPLATE
   :actor: Idea owner

   Improvements to the template are merged into an existing repository,
   keeping its own content.

Build Rust code to a verified quality bar
-----------------------------------------

.. uc:: Build Rust code to a verified quality bar
   :id: UC-RUST-QUALITY
   :actor: Idea owner, AI assistant

   The idea owner switches on the Rust quality process for a repository that
   contains Rust code. AI assistants then write code, tests, design items and
   analyses that CI checks against an automotive-grade bar: every line traced
   to the specification, every unit small and tested, every failure mode and
   attack vector argued to a mitigation. The idea owner reads one report to
   see where the code stands.

Evolve the template
-------------------

.. uc:: Evolve the template
   :id: UC-EVOLVE-TEMPLATE
   :actor: Idea owner, AI assistant

   A generic change is noticed in an idea repository, made in the template
   and synced back to all repositories.
