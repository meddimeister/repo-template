Continuous integration
======================

CI is defined once, in GitHub Actions format, in ``.github/workflows/ci.yml``.
The same file runs locally and, for the jobs the owner elects, on GitHub.

Workflow
--------

.. uml:: diagrams/ci_workflow.puml
   :caption: Jobs of the CI workflow
   :align: center

* **changes** lists the files changed since the base commit and decides
  whether the specification is affected (``spec/``, the Sphinx and PlantUML
  tools, Python dependencies, Bazel configuration).
* **build** builds and tests everything except the specification.
* **spec** builds the HTML and PDF specification, only when it is affected.
  On GitHub, the result is uploaded as an artifact.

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

Both build jobs install Bazel through the shared ``setup-bazel`` action, which
also points Bazel's download and action caches at a shared directory.

Local CI
--------

``bazel run //tools/ci:local`` runs the workflow on the developer's machine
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

Commands: ``bazel run //tools/ci:local -- status``, ``-- logs``, ``-- stop``;
``-- --foreground`` runs in the terminal, ``-- --all`` ignores change
detection.
