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
   :caption: Main targets and what they are made of
   :align: center

.. list-table::
   :header-rows: 1
   :widths: 40 60

   * - Command
     - Result
   * - ``bazel build //spec``
     - HTML specification
   * - ``bazel build //spec:pdf``
     - PDF specification, typeset with Typst
   * - ``bazel build //spec:diagrams``
     - Standalone SVG diagrams
   * - ``bazel build //spec:needs``
     - All needs and their links as ``needs.json``
   * - ``bazel test //traceability``
     - Checks the trace and reports its coverage (see :doc:`specification`)
   * - ``bazel test //...``
     - Checks: traceability, Python lock file is current, workflows pass
       actionlint
   * - ``bazel run //tools/ci:local``
     - Runs the CI workflow locally (see :doc:`ci`)
   * - ``bazel run //third_party/python:requirements.update``
     - Re-pins the Python dependencies
   * - ``bazel run //tools/copier -- update``
     - Merges template changes into the repository (see :doc:`template`)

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
