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
   :caption: Entry points and the plumbing behind them
   :align: center

Entry points
------------

Everything a person or CI calls is an *entry point*, declared in the root
``BUILD.bazel`` with ``entry_point()`` and called as ``//:<name>``. Nothing
else is public: the targets behind the entry points are plumbing, visible to
the root package and to the plumbing that uses them. This table is generated
from the root ``BUILD.bazel``; ``README.md`` and ``CLAUDE.md`` contain the
same list.

.. entry-points::

``bazel test //...`` runs every check at once.

Where things go
---------------

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Place
     - Holds
   * - ``BUILD.bazel`` (root)
     - The entry points, and only those
   * - ``tools/<tool>/``
     - One package per tool: pinned binary or package wrapper, Bazel rules
       (``defs.bzl``), scripts, checks
   * - ``third_party/<lang>/``
     - Pinned dependencies
   * - ``spec/``
     - The specification and the targets that build it
   * - ``.github/``
     - Workflow definitions; they call entry points or wildcards (``//...``)

The contract is checked by ``bazel test //:entry_points.test``: it fails when
``README.md`` or ``CLAUDE.md`` show a different list than the root
``BUILD.bazel``, or when they or this chapter show a ``bazel build|test|run``
command that calls plumbing. To add an entry point, declare it with
``entry_point()`` (project-specific ones at the end of the root
``BUILD.bazel``) and run ``bazel run //:entry_points.update``.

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
