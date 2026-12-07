Continuous integration
======================

CI is one Bazel target:

.. code-block:: sh

   bazel test //:ci

It passes when **every public target builds and every public test passes**.
The same command runs locally and on GitHub; there is nothing else in CI.

What ``//:ci`` contains
-----------------------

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
   :caption: What ``bazel test //:ci`` runs
   :align: center

   @startuml
   rectangle "~//:ci" as ci #E8F0FE
   rectangle "public tests\n(traceability, docs.check, hermeticity,\nlint.*, project tests)" as tests
   rectangle "public build and run targets\n(spec, spec.pdf, docs, format, copier,\nproject targets) + diagrams, needs.json" as builds
   ci --> tests : run
   ci --> builds : must build
   @enduml

Lints
-----

Every linter is a private test ``//tools/lint:<linter>``, public as
``//:lint.<linter>``. ``bazel test //:lint`` runs every public test whose
name starts with ``lint.``, so a project's own linter joins it when declared
as ``public(name = "lint.<linter>", command = "test", ...)`` in
``project.bzl``.

.. list-table::
   :header-rows: 1
   :widths: 35 65

   * - Lint
     - Checks
   * - ``//:lint.actionlint``
     - The GitHub Actions workflows (actionlint)
   * - ``//:lint.buildifier``
     - Every BUILD, ``.bzl`` and ``MODULE`` file is formatted and has no lint
       warnings (buildifier). ``bazel run //:format`` fixes the formatting
       and most warnings.

A package sees only its own files, so the linters and the hermeticity
checks read the repository's Bazel sources from ``@workspace_sources``
(``tools/sources/``): a repository rule that copies them and runs again when
one of them changes. The checks stay cached, sandboxed tests.

Why one target
--------------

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
caches persist between runs with ``actions/cache``), ``bazel test //:ci``.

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
