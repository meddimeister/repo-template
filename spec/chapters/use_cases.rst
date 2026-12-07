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

UC-1: Create a repository on GitHub
-----------------------------------

.. uc:: Create a repository on GitHub
   :id: UC-1
   :actor: Idea owner

   The idea owner clicks "Use this template". The new repository is
   initialized with its name and description and is ready to build.

UC-2: Create a repository locally
---------------------------------

.. uc:: Create a repository locally
   :id: UC-2
   :actor: Idea owner

   The idea owner generates a repository with copier from the command line.

UC-3: Work on the concept
-------------------------

.. uc:: Work on the concept
   :id: UC-3
   :actor: Idea owner, AI assistant, Reader

   The idea owner writes the specification in the dev container, with an AI
   assistant correcting language and drawing diagrams, and builds HTML and
   PDF for readers.

UC-4: Check changes with CI
---------------------------

.. uc:: Check changes with CI
   :id: UC-4
   :actor: Idea owner

   CI runs locally at no cost, as one command and before every push. The
   idea owner elects whether it also runs on GitHub.

UC-5: Update a repository from the template
-------------------------------------------

.. uc:: Update a repository from the template
   :id: UC-5
   :actor: Idea owner

   Improvements to the template are merged into an existing repository,
   keeping its own content.

UC-6: Evolve the template
-------------------------

.. uc:: Evolve the template
   :id: UC-6
   :actor: Idea owner, AI assistant

   A generic change is noticed in an idea repository, made in the template
   and synced back to all repositories.
