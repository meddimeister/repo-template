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
  the font library for PlantUML (the fonts are pinned in Bazel), Node (an exact version) and the Claude Code CLI,
  persistent shell history, and the GitHub CLI ``gh`` (an exact version;
  e.g. to elect CI on GitHub, see :doc:`ci`).
* **Extensions:** Bazel, Live Preview (HTML spec), PDF viewer, Claude Code.
* **Git hooks:** ``postCreateCommand`` points git at ``.githooks/``, whose
  ``pre-push`` runs ``bazel test //:ci`` (see :doc:`ci`).
* **Bazel sandbox:** the container runs with
  ``--security-opt=seccomp=unconfined`` and
  ``--security-opt=systempaths=unconfined``. Bazel's ``linux-sandbox`` needs
  them (user namespaces and its own ``/proc``) to isolate each action's
  network and ``/tmp``; without them Bazel silently falls back to a sandbox
  without network isolation, and ``bazel test //:hermeticity`` fails. Rebuild
  the container after this setting changes.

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
   * - ``~/.config/fnox``
     - The personal fnox key (``FNOX_AGE_KEY_FILE``), shared by the containers
       of all repositories: created once (see :doc:`secrets`)
   * - shell history
     - bash/zsh/fish history

Docker creates the volume roots as root; the container's ``onCreateCommand``
hands them to the ``vscode`` user. If a tool reports ``permission denied``
under ``~/.cache``, run ``sudo chown vscode:vscode ~/.cache``.
