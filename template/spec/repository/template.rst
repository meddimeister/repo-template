Template lifecycle
==================

Repositories are generated from a copier template, which owns the generic
parts and keeps them in sync.

.. uml:: diagrams/template.puml
   :caption: Creating and updating a repository
   :align: center

* **Create on GitHub:** "Use this template" copies the template repository;
  its ``Template`` workflow then renders the template with the new
  repository's name and description and commits the result.
* **Create locally:** ``copier copy <template> <directory>``.
* **Update:** ``bazel run //tools/copier -- update`` merges template changes
  made since the version in ``.copier-answers.yml``. Local edits are kept;
  conflicts are marked like in a git merge. Copier is a pinned Python package,
  so nothing needs to be installed.

The template repository
-----------------------

The template repository is itself a repository of this kind: its root is
rendered from its own ``template/`` directory, so it has the same dev
container, build, specification and CI. On top, it holds ``copier.yml`` (the
questions), ``template/`` (the source of all generic files) and the workflow
that initializes repositories created with "Use this template". A change to
the template is made in ``template/`` and then synced to the root with
``copier update``; CI checks that the root is in sync.

Ownership
---------

.. list-table::
   :header-rows: 1
   :widths: 50 50

   * - Template-owned (change in the template)
     - Project-owned (change here)
   * - Bazel configuration, ``tools/``, ``third_party/``, ``.devcontainer/``,
       ``.github/``, ``CLAUDE.md``, ``spec/conf.py``, ``spec/_typst/``,
       ``spec/repository/``
     - ``spec/chapters/``, project diagrams in ``spec/diagrams/``,
       ``README.md`` content, the "Project-specific notes" in ``CLAUDE.md``,
       project-specific code and workflows
