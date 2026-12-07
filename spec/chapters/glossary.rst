Glossary
========

.. glossary::

   Template repository
      The repository holding the copier template (``template/``); also a
      rendered repository itself.

   Idea repository
      A repository generated from the template for a new idea.

   Generic file
      A file that is the same in every repository (apart from rendered
      values) and is owned by the template.

   Copier answers
      ``.copier-answers.yml``: the answers and template version a repository
      was rendered with; ``copier update`` starts from it.

   Need
      A use case, requirement, decision or test in the specification: an
      object with a fixed ID that links to others (sphinx-needs).

   Local CI
      ``bazel test //:ci`` on the developer's machine: the same command as CI
      on GitHub.
