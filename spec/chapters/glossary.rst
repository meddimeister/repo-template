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

   Local CI
      The CI workflow run on the developer's machine with act and Docker.
