Continuous integration
======================

CI is defined once, in GitHub Actions format, in ``.github/workflows/ci.yml``.
The same file runs locally and, for the jobs the owner elects, on GitHub.

Pipeline
--------

.. uml:: diagrams/ci_workflow.puml
   :caption: The CI pipeline: jobs and their steps
   :align: center

The pipeline has three jobs. ``changes`` runs first; ``build`` and ``spec``
then run in parallel, each in a fresh container. Both install Bazel through
the shared ``setup-bazel`` action (pinned Bazelisk, shared download and action
caches), so every check is the same Bazel command a developer runs.

**changes**: what needs to run

.. list-table::
   :widths: 25 75

   * - Runs
     - When ``build`` or ``spec`` is elected
   * - Steps
     - Check out with full history; list the files changed since the base
       commit (previous push, pull request base, or last local CI success),
       uncommitted and untracked files included locally
   * - Result
     - Whether the specification is affected: a changed file matches
       ``SPEC_PATHS`` in the workflow (``spec/``, ``tools/sphinx/``,
       ``tools/plantuml/``, ``tools/entrypoints/``, ``third_party/python/``,
       the root ``BUILD.bazel``, Bazel configuration).
       Without a usable base commit (first push, run by hand, ``--all``)
       everything counts as affected.

**build**: everything except the specification documents

.. list-table::
   :widths: 25 75

   * - Runs
     - Always, when elected
   * - Steps
     - ``bazel build -- //... -//spec/...``, then
       ``bazel test -- //... -//spec/...``
   * - Checks
     - Every target builds; every test passes. Tests are found by Bazel, so a
       new test target joins the pipeline without a workflow change. Today:

       * ``//:traceability``: builds ``//:needs`` (fails on broken links,
         malformed IDs, requirements without a use case), fails on use cases
         without requirements, lists open ends (see :doc:`specification`)
       * ``//:requirements.test``: the Python lock file
         matches ``requirements.in`` (needs network access to PyPI)
       * ``//:actionlint``: the workflows are valid
       * ``//:entry_points.test``: ``README.md``, ``CLAUDE.md`` and this
         chapter show the entry points of the root ``BUILD.bazel`` (see
         :doc:`build`)

       The trace is checked here, on every change, not only when the
       specification changed: code and tests will be traced too.

**spec**: the specification documents

.. list-table::
   :widths: 25 75

   * - Runs
     - When elected and the specification is affected
   * - Steps
     - ``bazel build //spec/...``; on GitHub, upload HTML and PDF as the
       ``spec`` artifact
   * - Checks
     - The HTML, PDF, standalone diagrams and ``needs.json`` build without a
       single Sphinx or PlantUML warning: broken references, bad markup,
       diagram errors and trace errors all fail it

Template workflow
-----------------

``.github/workflows/template.yml`` comes with the template and is not part of
the pipeline above. In a repository created with "Use this template" its
``init`` job renders the template on the first run and commits the result;
after that it does nothing and may be deleted. In the template repository its
``test`` job checks that the root is in sync with ``template/`` and that a
freshly rendered example builds and passes its tests; it runs when
``CI_JOBS`` lists ``template``, or by hand.

Running on GitHub
-----------------

Local CI is the default; GitHub runs a job only when it is elected, so a new
repository spends nothing on GitHub until its owner decides otherwise.

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Trigger
     - Jobs that run
   * - Push to ``main``, pull request
     - Those listed in the repository variable ``CI_JOBS``: job names
       separated by spaces (``build spec``), or ``all``. Unset: none.
   * - By hand: "Run workflow", or ``gh workflow run ci.yml -f spec=true``
     - Those ticked in the form
   * - Local CI
     - All (the runner sets ``CI_JOBS=all``)

Set the variable in the repository settings (Secrets and variables →
Actions → Variables) or with ``gh variable set CI_JOBS --body "build"``.
Every job carries the same condition; ``changes`` runs when a job that needs
it is elected.

Local CI
--------

``bazel run //:ci`` runs the workflow on the developer's machine
with `act <https://github.com/nektos/act>`_, at no cost and in the
background, while work continues.

.. uml:: diagrams/ci_local.puml
   :caption: A local CI run
   :align: center

.. list-table::
   :header-rows: 1
   :widths: 25 37 38

   * - Aspect
     - GitHub
     - Local
   * - Base commit
     - previous push or pull request base
     - last commit that passed local CI, else the merge base with origin
   * - Code under test
     - the pushed commit
     - the working tree, including uncommitted changes
   * - Job image
     - GitHub's ``ubuntu-latest``
     - ``catthehacker/ubuntu:act-24.04``, pinned by digest
   * - Jobs
     - those elected (``CI_JOBS`` or by hand)
     - all
   * - Caches
     - per job
     - Docker volume shared by all runs
   * - Results
     - GitHub UI, spec artifact
     - ``status`` and ``logs`` commands, log files in ``.ci/``

Commands: ``bazel run //:ci -- status``, ``-- logs``, ``-- stop``;
``-- --foreground`` runs in the terminal, ``-- --all`` ignores change
detection.
