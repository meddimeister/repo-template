Architecture
============

System context
--------------

.. uml:: ../diagrams/system_context.puml
   :caption: System context
   :align: center

The structure of each repository (Bazel, dev container, CI) is described in
the "Repository" chapter.

The template repository
-----------------------

``template/`` is the single source of all generic files. Copier renders it
into idea repositories and into the root of the template repository itself.

.. uml:: ../diagrams/self_render.puml
   :caption: Where the generic files come from
   :align: center

.. list-table::
   :header-rows: 1
   :widths: 35 65

   * - Path
     - Role
   * - ``copier.yml``
     - The questions (project name, description, author)
   * - ``template/``
     - The template: files ending in ``.jinja`` are rendered, others copied
   * - ``.github/workflows/template.yml``
     - Initializes repositories created with "Use this template"; in the
       template repository, renders an example project, builds it and checks
       that the root is in sync with ``template/``
   * - ``.bazelignore``
     - Keeps Bazel out of ``template/``
   * - everything else
     - The template repository's own rendered project
