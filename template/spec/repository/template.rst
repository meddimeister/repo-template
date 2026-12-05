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
* **Update:** ``copier update`` merges template changes made since the version
  in ``.copier-answers.yml``. Local edits are kept; conflicts are marked like
  in a git merge.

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
       ``README.md`` content, project-specific code and workflows
