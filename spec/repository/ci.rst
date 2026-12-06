Continuous integration
======================

CI is defined once, in GitHub Actions format, in ``.github/workflows/ci.yml``
(the template's) and, for the project's own jobs, in the optional
``.github/workflows/project.yml``. The same files run locally and, for the
jobs the owner elects, on GitHub.

Pipeline
--------

The diagram and the table are generated from ``.github/workflows/ci.yml`` and
the public targets: each job with its steps, and the public targets its
Bazel commands run (a wildcard such as ``//...`` stands for every public
target it covers). ``README.md`` and ``CLAUDE.md`` contain the same table. If
the project has a ``project.yml``, its jobs follow as a second diagram and
table.

.. ci-pipeline::

Every job runs in a fresh container and installs Bazel through the shared
``setup-bazel`` action (pinned Bazelisk, shared download and action caches),
so every check is the same Bazel command a developer runs.

* **changes** lists the files changed since the base commit (previous push,
  pull request base, or last local CI success; locally including uncommitted
  and untracked files). The specification counts as affected when a changed
  file matches ``SPEC_PATHS`` in the workflow (``spec/``, ``tools/sphinx/``,
  ``tools/plantuml/``, ``tools/docs/``, ``third_party/python/``, the
  workflows, the root ``BUILD.bazel`` and ``project.bzl``, Bazel
  configuration, plus the project's patterns in ``.github/project-spec-paths``),
  or when there is no usable base commit (first push, run by hand, ``--all``).
* **build** builds and tests everything except the specification documents.
  Bazel finds the tests itself, so a new test target joins the pipeline
  without a workflow change. The trace is checked here, on every change, not
  only when the specification changed: code and tests will be traced too.
* **spec** builds HTML, PDF, standalone diagrams and ``needs.json`` without a
  single Sphinx or PlantUML warning, and on GitHub uploads HTML and PDF as the
  ``spec`` artifact.

Project workflow
----------------

The project's own jobs (deployment, end-to-end tests, ...) go into
``.github/workflows/project.yml``, never into ``ci.yml``, so template updates
do not touch them. The template does not create the file. ``bazel run //:ci``
runs it together with ``ci.yml``, the documentation renders it, and the same
rules apply: every job carries the ``CI_JOBS`` gate and a ``name:``, and calls
public targets or wildcards only.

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
