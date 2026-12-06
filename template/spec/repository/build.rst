Build system
============

Bazel builds everything. Bazelisk starts the version pinned in
``.bazelversion``; from there, Bazel fetches all tools itself.

Toolchains
----------

.. uml:: diagrams/toolchains.puml
   :caption: Where the tools come from
   :align: center

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Tool
     - Source and pinning
   * - Python 3.13
     - rules_python's hermetic interpreter (``MODULE.bazel``)
   * - Sphinx, sphinx-needs, themes, Typst, copier
     - Python packages, hash-pinned in ``third_party/python/requirements_lock.txt``
   * - The project's Python packages
     - Hash-pinned in ``third_party/python_project/requirements_lock.txt``
       (hub ``@project_pypi``)
   * - JDK 21
     - rules_java remote JDK (``.bazelrc``)
   * - PlantUML
     - Maven Central jar, ``sha256``-pinned (``MODULE.bazel``)
   * - actionlint
     - GitHub release binaries per platform, ``sha256``-pinned (``MODULE.bazel``)

Targets
-------

.. uml:: diagrams/targets.puml
   :caption: Public targets and the private targets behind them
   :align: center

Public targets
--------------

Everything a person or CI calls is a *public target*, declared with
``public()`` in the root ``BUILD.bazel`` (the template's) or in
``project.bzl`` (the project's), and called as ``//:<name>``. All other
targets are *private*: visible to the root package and to the private targets
that use them. This table is generated from both files;
``README.md`` and ``CLAUDE.md`` contain the same list.

.. public-targets::

``bazel test //:ci`` is the whole CI: every public target builds, every
public test passes (see :doc:`ci`).

Where things go
---------------

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Place
     - Holds
   * - ``BUILD.bazel`` (root)
     - The template's public targets, and only those
   * - ``project.bzl``
     - The project's public targets
   * - ``tools/<tool>/``
     - Private: one package per tool, with its pinned binary or package
       wrapper, Bazel rules (``defs.bzl``), scripts and checks
   * - ``third_party/<lang>/``
     - Private: pinned dependencies
   * - ``spec/``
     - Private: the specification and the targets that build it
   * - ``<package>/``
     - Private: the project's own code, libraries and tests
   * - ``.github/``
     - Workflow definitions; they call public targets or wildcards
       (``//...``)

``bazel test //:docs.check`` enforces this: it fails when ``README.md`` or
``CLAUDE.md`` show other public targets than the
sources, or when they, this chapter or a workflow show a
``bazel build|test|run`` command that calls a private target, or when
``ci.yml`` does more than ``bazel test //:ci``. To add a public target,
declare it with ``public()`` in ``project.bzl`` and run ``bazel run //:docs``;
it joins ``//:ci`` by itself (see :doc:`ci`).

Bazel rules
-----------

* ``sphinx_docs(name, conf, srcs, builder, options, out)``
  (``tools/sphinx/defs.bzl``) renders a Sphinx project: ``builder = "html"``
  (default) a directory, ``"typstpdf"`` a single PDF, ``"needs"`` a single
  ``needs.json``. Sphinx warnings fail the build unless
  ``warnings_as_errors = False``; ``options`` overrides ``conf.py`` values
  (``-D key=value``).
* ``plantuml_diagram(name, srcs, includes, format)``
  (``tools/plantuml/defs.bzl``) renders standalone ``.puml`` files to SVG or
  PNG, one diagram per file. PlantUML runs on the Bazel-managed JDK with its
  built-in Smetana layout engine, so Graphviz is not needed.
* Sphinx extensions in ``tools/sphinx/``: ``plantuml_images.py`` makes
  diagrams work in the PDF builder, ``reproducible_pdf.py`` pins the PDF
  timestamp, ``needs_compat.py`` makes sphinx-needs output reproducible and
  printable; ``tools/docs/`` adds ``.. public-targets::``.

Hermeticity
-----------

* ``--incompatible_strict_action_env``: actions see a fixed, minimal
  environment instead of the host's ``PATH``.
* Rules call tool targets (``//tools/sphinx:sphinx_build``,
  ``//tools/plantuml``) rather than programs on the host.
* Every download is pinned by version and hash; nothing is fetched during
  build actions.
* Outputs are reproducible: no timestamps or absolute paths (for example the
  PDF's creation date is fixed).
