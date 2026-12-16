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
     - ``spec/index.rst``, ``spec/ontology.yaml``, ``spec/chapters/``, project diagrams in
       ``spec/diagrams/`` (``*.puml``; the template creates these once and
       never updates them),
       ``README.md`` content, the "Project-specific notes" in ``CLAUDE.md``,
       the project's own packages and the extension points below

Project extension points
------------------------

The project extends the build and CI only through files of its own. The
template creates them once and never changes them again
(``_skip_if_exists`` in ``copier.yml``). A template update therefore never touches project content, and the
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
   * - CI checks
     - Public tests in ``project.bzl``
     - ``//:ci`` collects every public target
   * - Further spec inputs
     - ``PROJECT_SPEC_SRCS`` in ``project.bzl``
     - ``spec/BUILD.bazel`` adds them to the Sphinx build

How to extend
~~~~~~~~~~~~~

The project extends the build with the same means the template uses, from
files of its own. Template functionality comes from ``//tools/api``, the
template's API for the project: ``defs.bzl`` (``public()``, ``linter()``,
``plantuml_diagram``, ``platform_files``, ``TOOLS``, the pinned tools) and ``repositories.bzl``
(``workspace_sources``, for ``project.MODULE.bazel``). The template keeps it
stable across updates; everything else under ``tools/`` is internal and may
change, so ``bazel test //:docs.check`` rejects project files that load it.

**Code and tests.** Create a package (a folder with a ``BUILD.bazel``), e.g.
``compiler/``. Make the targets that become public visible to the root
package (``visibility = ["//:__pkg__"]``). ``bazel build //...`` and
``bazel test //...`` pick it up; for CI, declare its tests public (see
below).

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

``command = "test"`` makes it part of ``bazel test //:ci``; so does any
public target, which must build. Tests count for CI only when reachable from
a public test, so declare the project's tests public (e.g. one test suite per
package).

**A Bazel dependency.** Add ``bazel_dep(name = ..., version = ...)`` with an
exact version to ``project.MODULE.bazel``; Bazel records it in
``MODULE.bazel.lock`` (commit it). Downloads use ``http_archive`` with a
``sha256``.

**A Python package.** Add it to ``third_party/python_project/requirements.in``,
re-pin with the private target ``requirements.update`` in that package (it
needs network access) and use it as
``deps = ["@project_pypi//<name>"]``.

**A Bazel flag.** Add it to ``project.bazelrc``. It must keep the build
hermetic: no ``--action_env`` passthrough, no host tools, no unsandboxed
strategy (``bazel test //:hermeticity`` checks it).

**A CI check.** Make it a Bazel test and declare it public in
``project.bzl``; CI runs nothing but ``bazel test //:ci``. A check that
cannot be a hermetic Bazel test does not belong in CI. Name a linter
``lint.<type>`` and ``bazel test //:lint`` runs it too; name its formatter
``format.<type>`` and ``bazel run //:format`` runs it too.

**A linter and formatter.** Declare them with ``linter()`` in a package of
the project and make them public as ``lint.<type>`` and ``format.<type>``;
``//:lint``, ``//:format`` and ``//:ci`` then run them, with the same driver,
caching and messages as the template's own. For a file type the template
already collects, use its file group (``@workspace_sources//:python``, etc.)
and pick a new name (e.g. ``lint.mypy``); the template's names are taken. For
a new file type, declare a file repository of the project's own in
``project.MODULE.bazel``:

.. code-block:: python

   project_sources = use_repo_rule("//tools/api:repositories.bzl", "workspace_sources")

   project_sources(
       name = "project_sources",
       groups = {"proto": [".proto"]},  # ".ext" or a file name
   )

and the linter in a package, e.g. ``lint/BUILD.bazel``. The commands are
split like a shell would, but no shell runs them; ``{<tool>}`` stands for a
tool's path, ``{files}`` for the files:

.. code-block:: python

   load("//tools/api:defs.bzl", "TOOLS", "linter")

   linter(
       name = "proto",
       srcs = "@project_sources//:proto",
       check = ["{buf} format --diff --exit-code {files}"],
       fix = ["{buf} format --write {files}"],
       tools = {"buf": "@buf//:buf"},  # pinned in project.MODULE.bazel
   )

``TOOLS`` holds the template's pinned tools (ruff, dprint and its plugins,
shellcheck, shfmt, yamllint, ...) for reuse, e.g.
``tools = {"ruff": TOOLS["ruff"]}``. Then in ``project.bzl``:

.. code-block:: python

   public(name = "lint.proto", actual = "//lint:proto", command = "test", doc = "...")
   public(name = "format.proto", actual = "//lint:proto.format", command = "run", doc = "...")

**A tool.** Pin it in ``project.MODULE.bazel``: a ``bazel_dep``, or prebuilt
binaries per platform with ``http_archive`` or ``http_file`` and a
``sha256`` (see the template's linters in ``MODULE.bazel``). Run it from a
test, a ``py_binary`` or a rule of the project's own; never from the host
``PATH``.

**A diagram outside the spec.** ``plantuml_diagram`` from
``//tools/api:defs.bzl`` renders PlantUML files with the pinned PlantUML.

**A further spec input**, e.g. code shown in the spec with
``literalinclude``: add its label to ``PROJECT_SPEC_SRCS`` in ``project.bzl``
(visible to ``//spec:__pkg__``); Bazel then rebuilds the spec whenever it
changes.

