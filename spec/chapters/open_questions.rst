Open questions
==============

.. list-table::
   :header-rows: 1
   :widths: 10 60 30

   * - ID
     - Question
     - Status
   * - OQ-1
     - Should the template be versioned with release tags instead of always
       using the latest commit?
     - Open
   * - OQ-2
     - Should GitHub CI cache Bazel downloads between runs?
     - Resolved: yes, with ``actions/cache`` (:need:`DEC-ONE-CI-TARGET`)
   * - OQ-3
     - rules_python reserves the pip hub name ``pypi``; rename the hub before
       the next rules_python upgrade.
     - Open
   * - OQ-4
     - Should PlantUML's fonts become hermetic instead of coming from the
       host or the CI image?
     - Resolved: yes, the fonts are a pinned download; only the system's
       font library (like the C library) comes from the host
   * - OQ-5
     - How are code and tests linked to requirements: sphinx-codelinks for
       comments in code, sphinx-test-reports for test results (JUnit XML from
       Bazel), or both?
     - Proposed: one trace model of our own (:need:`DEC-RUST-ONE-TRACE-MODEL`)
   * - OQ-6
     - Should local CI offer a clean-checkout mode (``bazel test //:ci`` in a
       fresh ``git worktree``), so untracked files cannot hide a failure?
     - Open
   * - OQ-7
     - The template repository's own checks in ``template.yml`` (root in sync,
       example renders, extension points survive an update) use git, network
       and nested Bazel runs, so they are not part of ``//:ci``. Can they be
       made hermetic Bazel tests, or do they stay a separate workflow?
     - Open

All open ``todo`` items in this document:

.. todolist::
