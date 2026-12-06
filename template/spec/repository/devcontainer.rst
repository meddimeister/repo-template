Development environment
=======================

The dev container (``.devcontainer/``) gives every developer the same
environment, for example via "Reopen in Container" in VS Code.

.. uml:: diagrams/devcontainer.puml
   :caption: Dev container, host and volumes
   :align: center

Contents
--------

* **Base image:** Ubuntu 24.04 (``mcr.microsoft.com/devcontainers/base``).
* **Features**, pinned in ``devcontainer-lock.json``: Bazelisk and buildifier,
  fonts for PlantUML, Node (an exact version) and the Claude Code CLI, persistent shell history,
  the Docker CLI connected to the host's Docker engine, and the GitHub CLI
  ``gh`` (an exact version; e.g. to elect CI jobs, see :doc:`ci`).
* **Extensions:** Bazel, Live Preview (HTML spec), PDF viewer, Claude Code.

Persistence
-----------

Rebuilding the container keeps everything that lives on Docker volumes:

.. list-table::
   :header-rows: 1
   :widths: 35 65

   * - Volume
     - Contents
   * - ``~/.cache``
     - Bazel's and Bazelisk's downloads and build cache
   * - ``~/.claude``
     - Claude Code login, settings and sessions (``CLAUDE_CONFIG_DIR``);
       resume a session with ``claude --continue`` or ``--resume``
   * - ``~/.gh``
     - GitHub CLI login (``GH_CONFIG_DIR``), shared by the containers of all
       repositories: ``gh auth login`` once
   * - shell history
     - bash/zsh/fish history
   * - CI cache
     - Bazel caches of the local CI runs (see :doc:`ci`)

Docker creates the volume roots as root; the container's ``onCreateCommand``
hands them to the ``vscode`` user. If a tool reports ``permission denied``
under ``~/.cache``, run ``sudo chown vscode:vscode ~/.cache``.

Docker
------

The container does not run its own Docker engine. It talks to the host's
engine, so containers it starts (the local CI jobs) run next to it on the
host, not inside it.
