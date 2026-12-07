Repository overview
===================

Principles
----------

* **Everything is a Bazel target.** Building the spec, running checks and
  CI itself (``bazel test //:ci``) go through ``bazel build``,
  ``bazel test`` or ``bazel run``.
* **Hermetic builds.** Bazel downloads and pins every tool (Python, Java,
  PlantUML, Typst, CI tools). The host only needs Bazelisk.
* **One environment everywhere.** The dev container and GitHub Actions run
  the same pinned tools and the same CI command.
* **Template-driven.** Generic tooling lives in the template and reaches
  every repository through ``copier update``; repositories hold only
  project content.

Building blocks
---------------

.. uml:: diagrams/overview.puml
   :caption: Building blocks of the repository
   :align: center

Folder structure
----------------

.. code-block:: text

   .
   ├── .claude/skills/       agent skills, adapted from Matt Pocock's set
   ├── .claude/settings.json agent hooks (spec check), permissions, output style
   ├── .claude/output-styles/ how agents report: short, outcome first
   ├── .mcp.json             MCP servers for agents: fnox, for secrets
   ├── .copier-answers.yml   template version and answers (copier update)
   ├── .githooks/pre-push    runs bazel test //:ci before every push
   ├── .bazelrc              Bazel flags (hermetic environment, toolchains)
   ├── .bazelversion         Bazel version, picked up by Bazelisk
   ├── BUILD.bazel           the public targets (bazel <command> //:<name>)
   ├── REPO.bazel            directories Bazel skips (.claude/worktrees)
   ├── MODULE.bazel(.lock)   external dependencies and their resolved versions
   ├── project.bzl           the project's public targets          (project-owned)
   ├── project.MODULE.bazel  the project's module dependencies     (project-owned)
   ├── project.bazelrc       the project's Bazel flags             (project-owned)
   ├── fnox.toml             the project's encrypted secrets       (project-owned)
   ├── .devcontainer/        dev container definition, feature lock, fnox key setup
   ├── .github/              CI workflow; setup-bazel and setup-fnox actions
   ├── CLAUDE.md             ground rules for humans and AI assistants
   ├── spec/                 the specification
   │   ├── chapters/         the project's concept            (project-owned)
   │   ├── repository/       this part: repository architecture (template-owned)
   │   ├── diagrams/         project diagrams (project-owned), shared diagram style
   │   └── _typst/           PDF layout
   ├── third_party/python/   the template's Python packages (requirements.in + lock file)
   ├── third_party/python_project/  the project's Python packages  (project-owned)
   └── tools/                private targets, one package per tool
       ├── api/              the template's API for the project (stable)
       ├── copier/           pinned copier, for template updates
       ├── docs/             renders public targets and CI into the docs
       ├── hermeticity/      checks that the build is hermetic (//:hermeticity)
       ├── lint/             one linter per file type (//:lint.<type>, //:format.<type>)
       ├── plantuml/         PlantUML rule and binary
       ├── public/           public() and the suites behind //:ci, //:lint, //:format
       ├── sources/          the repository's sources as check inputs
       ├── sphinx/           Sphinx rule, sphinx-build and extensions
       └── traceability/     trace check over needs.json
