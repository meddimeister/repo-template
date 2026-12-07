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
  fonts for PlantUML, Node (an exact version) and the Claude Code CLI,
  persistent shell history, and the GitHub CLI ``gh`` (an exact version;
  e.g. to elect CI on GitHub, see :doc:`ci`).
* **Extensions:** Bazel, Live Preview (HTML spec), PDF viewer, Claude Code.
* **Git hooks:** ``postCreateCommand`` points git at ``.githooks/``, whose
  ``pre-push`` runs ``bazel test //:ci`` (see :doc:`ci`).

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

Docker creates the volume roots as root; the container's ``onCreateCommand``
hands them to the ``vscode`` user. If a tool reports ``permission denied``
under ``~/.cache``, run ``sudo chown vscode:vscode ~/.cache``.
