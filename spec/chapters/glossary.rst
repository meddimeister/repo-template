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

   Unit
      The Rust code that ``Unit:`` comments assign to one design item,
      usually one source file; the smallest item with its own design item
      and unit tests.

   Multi-unit
      Several units of one component working together through internal
      interfaces.

   Component
      One Rust crate, used through its public API.

   Integration
      Several components, or a built program, working together.

   Design item
      The description of a component or unit in the specification: a need
      that code and tests trace to.

   Failure mode
      A way a component or unit can fail, analyzed in the safety analysis
      and closed by a tested mitigation or a low-complexity argument.

   Threat
      An attack on a component in one attack vector category, analyzed in
      the cybersecurity analysis and closed by a tested control or argued
      not applicable.
