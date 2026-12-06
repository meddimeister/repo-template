Stakeholders and use cases
==========================

Stakeholders
------------

.. list-table::
   :header-rows: 1
   :widths: 20 80

   * - Stakeholder
     - Interest
   * - Idea owner
     - Starts repositories for new ideas quickly and works on the concept
       instead of the tooling.
   * - AI assistant
     - Works within clear, written rules and recognizes changes that belong
       in the template.
   * - Reader
     - Reads a concept as HTML or PDF without installing anything.

Use cases
---------

UC-1: Create a repository on GitHub
   The idea owner clicks "Use this template". The new repository is
   initialized with its name and description and is ready to build.

UC-2: Create a repository locally
   The idea owner generates a repository with copier from the command line.

UC-3: Work on the concept
   The idea owner writes the specification in the dev container and builds
   HTML and PDF.

UC-4: Check changes with CI
   CI runs on GitHub and, without cost, locally in the background.

UC-5: Update a repository from the template
   Improvements to the template are merged into an existing repository,
   keeping its own content.

UC-6: Evolve the template
   A generic change is noticed in an idea repository, made in the template
   and synced back to all repositories.
