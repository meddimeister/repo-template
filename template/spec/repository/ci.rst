Continuous integration
======================

CI is one Bazel target:

.. code-block:: sh

   bazel test //:ci

It passes when **every public target builds and every public test passes**.
The same command runs locally and on GitHub; there is nothing else in CI.

Contents of ``//:ci``
---------------------

``public_suites()`` (``tools/public/defs.bzl``) is called in the root
``BUILD.bazel`` after all public targets, the template's and the project's
(``project.bzl``). The root package holds public targets only, so it collects
every alias and test suite there:

* every public **test** (``public(command = "test")``) runs: today
  ``//:traceability``, ``//:docs.check``, ``//:hermeticity``, the lints and
  the project's public tests;
* every public **build** and **run** target must build: the specification
  (HTML and PDF), the documentation renderer, buildifier, copier, and the
  project's public targets; the standalone diagrams and ``needs.json`` are
  added explicitly.

A new public target therefore joins CI without any further change. A test
counts for CI when it is reachable from a public test: a project declares
its tests public in ``project.bzl``, e.g. one public test suite per package.

.. uml::
   :caption: The checks ``bazel test //:ci`` runs
   :align: center

   @startuml
   rectangle "~//:ci" as ci #E8F0FE
   rectangle "public tests\n(traceability, docs.check, hermeticity,\nlint.*, project tests)" as tests
   rectangle "public build and run targets\n(spec, spec.pdf, docs, format, copier,\nproject targets) + diagrams, needs.json" as builds
   ci --> tests : run
   ci --> builds : must build
   @enduml

Lints and formatters
--------------------

Every file type has one linter, declared the same way with ``linter()``
(``tools/lint/defs.bzl``) and run by one driver (``tools/lint/lint.py``):

* ``//:lint.<type>`` is a test that checks every file of the type and fails
  on a finding. ``bazel test //:lint`` runs every public test whose name
  starts with ``lint.``.
* ``//:format.<type>``, where the tools can fix, formats the files in place
  and fixes what it can, then reports what is left. ``bazel run //:format``
  runs every public run target whose name starts with ``format.``.

A project's own linter joins both: declared with ``linter()`` from
``//tools/api:defs.bzl`` and made public in ``project.bzl`` as
``lint.<type>`` and ``format.<type>`` (see "Extending" in
:doc:`template`).

.. list-table::
   :header-rows: 1
   :widths: 25 45 30

   * - Type
     - Files
     - Tools
   * - ``starlark``
     - BUILD, ``.bzl`` and ``MODULE`` files
     - buildifier
   * - ``python``
     - ``.py``
     - ruff (lint and format)
   * - ``shell``
     - ``.sh``, ``.bash`` and the git hooks
     - shfmt, shellcheck
   * - ``json``
     - ``.json``
     - dprint
   * - ``yaml``
     - ``.yml``, ``.yaml``
     - dprint, yamllint
   * - ``markdown``
     - ``.md``
     - dprint
   * - ``toml``
     - ``.toml``
     - dprint
   * - ``rst``
     - ``.rst``; checked only, never rewritten: the spec's text is written by
       people
     - sphinx-lint
   * - ``github_actions``
     - ``.github/workflows/``; checked only
     - actionlint

The tools' settings are in ``tools/lint/`` (``ruff.toml``, ``dprint.json``,
``yamllint.yaml``). The generated public targets table in ``README.md`` and
``CLAUDE.md`` is rendered already formatted, so ``//:docs`` and
``//:format.markdown`` agree.

A package sees only its own files, so the linters and the hermeticity
checks read the repository's sources from ``@workspace_sources``
(``tools/sources/``): a repository rule that copies them, grouped by file
type, and runs again when one of them changes. It leaves out the paths in
``.bazelignore`` and ``.copier-answers.yml`` (written by copier). The checks
stay cached, sandboxed tests.

Reasons for one target
----------------------

* **One truth.** Local CI and GitHub CI are the same command, so a green
  ``bazel test //:ci`` before pushing means a green CI.
* **Bazel decides what changed.** Unchanged inputs come from the cache; only
  what a change affects is rebuilt and retested. There is no hand-kept list
  of paths that trigger the specification build.
* **Hermetic by construction.** Every check is a Bazel target under the
  ground rules: pinned tools, no host programs, no network inside actions.
  ``bazel test //:docs.check`` fails if ``.github/workflows/ci.yml`` does
  anything but check out, set up Bazel and run ``bazel test //:ci``; a check
  that cannot be a Bazel target does not belong in CI.

Before every push
-----------------

The git hook ``.githooks/pre-push`` runs ``bazel test //:ci``; a failing CI
stops the push (skip it once with ``git push --no-verify``). The dev container
activates it (``git config core.hooksPath .githooks``); elsewhere, run that
command once. Bazel's cache keeps it fast when little changed. Bazel tests
the working tree, so uncommitted changes count, although the push does not
send them.

On GitHub
---------

``.github/workflows/ci.yml`` has one job: check out, set up Bazel through the
shared ``setup-bazel`` action (pinned Bazelisk; the download and action
caches persist between runs with ``actions/cache``; on GitHub's hosted
runners it first deletes the preinstalled SDKs the build never uses, since
the runner's free disk is too small for toolchains Bazel downloads itself),
``bazel test //:ci``.

Local CI is the default; GitHub runs the job only when it is elected, so a
new repository spends nothing on GitHub until its owner decides otherwise.

.. list-table::
   :header-rows: 1
   :widths: 35 65

   * - Trigger
     - Runs
   * - Push to ``main``, pull request
     - When the repository variable ``CI_JOBS`` is ``ci`` or ``all``;
       unset: nothing
   * - By hand: "Run workflow", or ``gh workflow run ci.yml``
     - Always

Set the variable in the repository settings (Secrets and variables →
Actions → Variables) or with ``gh variable set CI_JOBS --body ci``.

Template workflow
-----------------

``.github/workflows/template.yml`` comes with the template and is not part of
CI. In a repository created with "Use this template" its ``init`` job renders
the template on the first run and commits the result; after that it does
nothing and may be deleted.
