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
   * - Further spec inputs
     - ``PROJECT_SPEC_SRCS`` in ``project.bzl``; the optional
       ``.github/project-spec-paths``: one extended regex per line
     - ``spec/BUILD.bazel`` adds them to the Sphinx build; the ``changes``
       job adds the patterns to ``SPEC_PATHS``

How to extend
~~~~~~~~~~~~~

**Code and tests.** Create a package (a folder with a ``BUILD.bazel``), e.g.
``compiler/``. Make the targets that become public visible to the root
package (``visibility = ["//:__pkg__"]``). ``bazel build //...``,
``bazel test //...`` and the CI ``build`` job pick it up without further
changes.

**A public target.** Add a ``public()`` call to ``project_public_targets()``
in ``project.bzl``, then run ``bazel run //:docs``:

.. code-block:: python

   def project_public_targets():
       public(
           name = "compile",
           actual = "//compiler:main",
           command = "run",          # build, test or run
           doc = "Compiles a process model",
           usage = "-- <model.yaml>",
       )

``command = "test"`` makes it part of ``bazel test //...`` as well, and so
of the CI ``build`` job, which the pipeline table then shows.

**A Bazel dependency.** Add ``bazel_dep(name = ..., version = ...)`` with an
exact version to ``project.MODULE.bazel``; Bazel records it in
``MODULE.bazel.lock`` (commit it). Downloads use ``http_archive`` with a
``sha256``.

**A Python package.** Add it to ``third_party/python_project/requirements.in``,
re-pin with the private target ``requirements.update`` in that package (it
needs network access) and use it as
``deps = ["@project_pypi//<name>"]``.

**A Bazel flag.** Add it to ``project.bazelrc``. It must keep the build
hermetic: no ``--action_env`` passthrough, no host tools.

**A CI job.** Create ``.github/workflows/project.yml``. Every job carries the
``CI_JOBS`` gate and a ``name:``, and calls public targets or wildcards
only; then run ``bazel run //:docs``:

.. code-block:: yaml

   name: Project

   on:
     push:
     pull_request:
     workflow_dispatch:

   jobs:
     e2e:
       name: End-to-end tests
       if: >-
         github.event_name == 'workflow_dispatch'
         || vars.CI_JOBS == 'all'
         || contains(format(' {0} ', vars.CI_JOBS), ' e2e ')
       runs-on: ubuntu-latest
       steps:
         - name: Check out
           uses: actions/checkout@v5
         - name: Set up Bazel
           uses: ./.github/actions/setup-bazel
         - name: Run the end-to-end tests
           run: bazel test //:e2e

**A further spec input**, e.g. code shown in the spec with
``literalinclude``: add its label to ``PROJECT_SPEC_SRCS`` in ``project.bzl``
(visible to ``//spec:__pkg__``), and its path as an extended regex to
``.github/project-spec-paths`` (one per line, ``#`` for comments), so CI
rebuilds the spec when it changes.

