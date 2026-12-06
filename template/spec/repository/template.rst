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
* **Update:** ``bazel run //:copier -- update`` merges template changes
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
       the project's own packages and the extension points below

Project extension points
------------------------

The project extends the build and CI only through files of its own. The
template creates the first four once and never changes them again
(``_skip_if_exists`` in ``copier.yml``); the optional ones it does not create
at all. A template update therefore never touches project content, and the
template-owned files stay free of it.

.. list-table::
   :header-rows: 1
   :widths: 25 40 35

   * - Need
     - Project-owned file
     - Hooked in by
   * - Code, libraries, tests
     - The project's own packages, e.g. ``compiler/BUILD.bazel``
     - ``//...``: ``bazel build``/``test`` and CI find them
   * - Public targets
     - ``project.bzl``: ``public()`` calls in ``project_public_targets()``
     - The root ``BUILD.bazel`` calls it; the docs list them
   * - Bazel module dependencies
     - ``project.MODULE.bazel``
     - ``include()`` in ``MODULE.bazel``
   * - Bazel flags
     - ``project.bazelrc``
     - ``try-import`` in ``.bazelrc``
   * - Python packages
     - ``third_party/python_project/requirements.in`` and its lock file
     - The ``@project_pypi`` hub in ``MODULE.bazel``
   * - CI jobs (optional)
     - ``.github/workflows/project.yml``
     - ``bazel run //:ci`` runs it with ``ci.yml``; the docs render it
   * - Further spec inputs (optional)
     - ``.github/project-spec-paths``: one extended regex per line
     - Added to ``SPEC_PATHS`` in the ``changes`` job
