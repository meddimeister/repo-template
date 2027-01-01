Build system
============

Bazel builds everything. Bazelisk starts the version pinned in
``.bazelversion``; from there, Bazel fetches all tools itself.

Toolchains
----------

.. uml:: diagrams/toolchains.puml
   :caption: The sources of the tools
   :align: center

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Tool
     - Source and pinning
   * - Python 3.15
     - rules_python's hermetic interpreter (``MODULE.bazel``)
   * - Sphinx, sphinx-needs, themes, Typst, copier
     - Python wheels, hash-pinned in ``third_party/python/requirements_lock.txt``
       (hub ``@tools_pypi``)
   * - sphinxcontrib-plantuml
     - PyPI source archive, ``integrity``-pinned (``MODULE.bazel``): it has
       no wheel, and building one would fetch unpinned build tools
   * - The project's Python packages
     - Wheels, hash-pinned in ``third_party/python_project/requirements_lock.txt``
       (hub ``@project_pypi``)
   * - JDK 25
     - rules_java remote JDK (``.bazelrc``)
   * - PlantUML
     - Maven Central jar, ``sha256``-pinned (``MODULE.bazel``)
   * - actionlint, ruff, shellcheck, shfmt, dprint
     - GitHub release binaries per platform, ``sha256``-pinned (``MODULE.bazel``)
   * - dprint plugins (JSON, YAML, Markdown, TOML)
     - Wasm files from plugins.dprint.dev, ``sha256``-pinned (``MODULE.bazel``)
   * - yamllint, sphinx-lint
     - Python wheels, hash-pinned in ``third_party/python/requirements_lock.txt``
   * - buildifier
     - The ``buildifier_prebuilt`` module (``MODULE.bazel``)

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

Places of things
----------------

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

* ``sphinx_docs(name, conf, srcs, diagrams, builder, options, out)``
  (``tools/sphinx/defs.bzl``) renders a Sphinx project: ``builder = "html"``
  (default) a directory, ``"typstpdf"`` a single PDF, ``"needs"`` a single
  ``needs.json``; ``needs_json = True`` makes a directory build write
  ``needs.json`` too (output group ``needs_json``). Sphinx warnings fail the
  build unless ``warnings_as_errors = False``; ``options`` overrides
  ``conf.py`` values (``-D key=value``). ``diagrams`` names
  ``plantuml_diagram`` targets: Sphinx takes their pictures and starts
  PlantUML only for diagrams written into a document.
* ``plantuml_diagram(name, srcs, includes, format)``
  (``tools/plantuml/defs.bzl``) renders standalone ``.puml`` files to SVG or
  PNG, one diagram per file. PlantUML runs on the Bazel-managed JDK with its
  built-in Smetana layout engine, so Graphviz is not needed.
* ``platform_files(name, srcs, platform, compilation_mode)``
  (``tools/platform/defs.bzl``) builds ``srcs`` for another platform than the
  host's, for example WebAssembly or a server's CPU, optionally in another
  compilation mode (``"opt"`` for a release).
* Sphinx extensions in ``tools/sphinx/``: ``plantuml_images.py`` makes
  diagrams work in the PDF builder, ``reproducible_pdf.py`` pins the PDF
  timestamp, ``needs_compat.py`` makes sphinx-needs output reproducible and
  printable; ``tools/docs/`` adds ``.. public-targets::``.

Hermeticity
-----------

A hermetic build depends only on what Bazel fetched and pinned itself. That
makes results the same on every machine, and it is what makes caching safe:
Bazel reuses an output when the inputs are unchanged, which is only correct
when the inputs fully determine the output.

* **No host tools.** Rules run tool targets with ``ctx.actions.run``
  (``//tools/sphinx:sphinx_build``, ``//tools/plantuml``), never a host
  shell (``run_shell``, ``genrule``, ``sh_*``) or the host environment
  (``use_default_shell_env``); ``--incompatible_strict_action_env`` fixes the
  ``PATH`` of the actions of Bazel's own rulesets.
* **No network in actions.** ``--sandbox_default_allow_network=false``;
  downloads happen only in repository rules.
* **No host configuration or data.** On Linux, actions and tests see empty
  folders in place of ``/etc``, ``/usr/share``, ``/usr/local``, ``/opt``,
  ``/var`` and the like (``--sandbox_tmpfs_path``), as on a freshly
  installed machine: no host fonts, certificates or tool configuration
  (OpenSSL, Node, git) change their results. The host still provides the
  kernel, the C library and the programs Bazel's own test runner uses.
* **Everything pinned.** Every download has a hash; Python packages are
  prebuilt wheels (``download_only = True``), since building an sdist would
  run unpinned build tools.
* **Reproducible outputs.** No timestamps, absolute paths or random values
  (for example the PDF's creation date is fixed). A reproducible output
  also lets everything built from it be served from the cache.
* **One cache for every working copy.** ``--disk_cache`` keeps results in
  ``~/.cache/bazel/disk-cache``: a new clone or worktree reuses what another
  already built from the same inputs. Bazel removes the oldest results when
  it grows past 50 GB.
  Steps are keyed without their configuration
  (``--experimental_output_paths=strip``), so alike steps run once.

``bazel test //:hermeticity`` checks all of this (``tools/hermeticity/``):

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Test
     - Checks
   * - ``sources``
     - The ``.bazelrc`` files (no ``--action_env``, no unsandboxed strategy,
       no network; the required flags are set, no cache turned off), the BUILD and ``.bzl`` files
       (none of the constructs above, no tags that leave the sandbox or the cache), the
       ``MODULE`` files (every download and override pinned, wheels only) and
       the Python lock files (every package hash-pinned). A line that must
       break a rule carries the comment ``hermeticity: allow``.
   * - ``actions``
     - Every action of this repository's targets that ``//:ci`` builds or
       tests, also those created by third-party macros: none runs the host
       shell, no target is tagged ``local``, ``no-sandbox`` or
       ``requires-network``.
   * - ``host``
     - The host folders listed above are empty inside the sandbox.
   * - ``network``
     - A test inside the sandbox has no network. It fails when Bazel cannot
       sandbox the network, e.g. when the container blocks the user
       namespaces Bazel's ``linux-sandbox`` needs.
   * - ``reproducible``
     - Every public build target (and the diagrams and ``needs.json``) is
       built a second time, in its own output directory, and compared byte
       for byte with the first build. The second build never takes the
       first one's outputs from the shared cache: its slow steps carry a
       mark that makes them steps of their own, so the cache holds the
       results of both builds; its other steps do not use the cache. A slow
       step without the mark fails the build. The files that
       build scripts of Rust packages write are compared too, although they
       are no final output.
       Running a test is a measurement, not a build: where an output is made from one
       (the coverage of Rust tests), both builds use the same measurement.

Speed
-----

A change runs only the steps it affects, and a fresh working copy reuses what
another one built. Both are easily lost without any check failing, so they
are ground rule 5 (``CLAUDE.md``). A check is never weakened for speed.

.. list-table::
   :header-rows: 1
   :widths: 30 40 30

   * - Rule
     - Reason
     - Kept by
   * - **Narrow inputs:** a target reads only the files it needs; only lints
       and consistency checks read every source, and nothing depends on them
     - A step runs again when any of its inputs changes, used or not
     - Review
   * - **No volatile content:** no line numbers, absolute or sandbox paths, or
       names made from them, in anything other steps read
     - One differing byte makes all that builds on it run again, also when
       the final outputs turn out equal
     - ``reproducible`` (final outputs and Rust packages' build scripts)
   * - **Reuse is the default:** no step or flag opts out of the caches
     - A step without a cache runs in every working copy
     - ``sources``; exceptions carry a reason and ``hermeticity: allow``
   * - **Only the own code** is instrumented or built specially
     - Third-party packages are the bulk of the code and not what is measured
     - Review
   * - **One configuration:** a check's settings go on its own step (an
       aspect), not on a transition
     - A transition compiles everything the check depends on once more
     - Review
   * - **Split slow steps** and tests into parts of similar length and declare
       the cores they use (``resource_set``, the tag ``cpu:<n>``)
     - Parts run side by side, and only the affected ones, without
       overloading the machine; one that needs many cores waits until they
       are free at once and ends last
     - Review
   * - **Measure** a small edit and a fresh clone before and after a change to
       the build (``bazel test //:ci --profile=<file>``)
     - A slowdown shows nowhere else
     - Review; the template's own tests check that a second working copy
       builds nothing slow again

When ``reproducible`` names a package's build script, set the variable that
causes the difference with ``crate.annotation(build_script_env = ...)``
(``"DEBUG": "false"`` for C code with debug information), or patch the script
(``patches``), in ``project.MODULE.bazel``.
