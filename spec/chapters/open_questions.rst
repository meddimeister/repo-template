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
     - Open
   * - OQ-3
     - rules_python reserves the pip hub name ``pypi``; rename the hub before
       the next rules_python upgrade.
     - Open
   * - OQ-4
     - Should PlantUML's fonts become hermetic instead of coming from the
       host or the CI image?
     - Open
   * - OQ-5
     - How are code and tests linked to requirements: sphinx-codelinks for
       comments in code, sphinx-test-reports for test results (JUnit XML from
       Bazel), or both?
     - Open

All open ``todo`` items in this document:

.. todolist::
