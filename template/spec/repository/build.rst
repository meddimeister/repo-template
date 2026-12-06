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
   * - JDK 21
     - rules_java remote JDK (``.bazelrc``)
   * - PlantUML
     - Maven Central jar, ``sha256``-pinned (``MODULE.bazel``)
   * - act, actionlint
     - GitHub release binaries per platform, ``sha256``-pinned (``MODULE.bazel``)

Targets
-------

.. uml:: diagrams/targets.puml
   :caption: Public targets and the private targets behind them
   :align: center

Public targets
--------------

Everything a person or CI calls is a *public target*, declared in the root
``BUILD.bazel`` with ``public()`` and called as ``//:<name>``. All other
targets are *private*: visible to the root package and to the private targets
that use them. This table is generated from the root ``BUILD.bazel``;
``README.md`` and ``CLAUDE.md`` contain the same list.

.. public-targets::

``bazel test //...`` runs every check at once.

Where things go
---------------

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Place
     - Holds
   * - ``BUILD.bazel`` (root)
     - The public targets, and only those
   * - ``tools/<tool>/``
     - Private: one package per tool, with its pinned binary or package
       wrapper, Bazel rules (``defs.bzl``), scripts and checks
   * - ``third_party/<lang>/``
     - Private: pinned dependencies
   * - ``spec/``
     - Private: the specification and the targets that build it
   * - ``.github/``
     - Workflow definitions; they call public targets or wildcards
       (``//...``)

``bazel test //:docs.check`` enforces this: it fails when ``README.md`` or
``CLAUDE.md`` show other public targets or another CI pipeline than the
sources, or when they, this chapter or ``ci.yml`` show a
``bazel build|test|run`` command that calls a private target. To add a public
target, declare it with ``public()`` (project-specific ones at the end of the
root ``BUILD.bazel``) and run ``bazel run //:docs``.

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
