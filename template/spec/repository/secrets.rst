Secrets
=======

Access tokens and other credentials reach the dev container, CI and AI
agents one way: `fnox <https://fnox.jdx.dev>`_ with the project's
``fnox.toml``. Values are encrypted in the file with
`age <https://age-encryption.org>`_; whoever holds a key listed in its
``recipients`` can decrypt them. The file is versioned like code, so adding
or rotating a secret is a reviewed change, and fnox can later move a secret
to a password manager or cloud store without changing how it is used.

Secrets never reach Bazel actions: builds and ``bazel test //:ci`` stay
hermetic and need none. They are for what runs outside the build: pushing,
publishing, deploying, calling external services, ``bazel run`` tasks.

.. list-table::
   :header-rows: 1
   :widths: 18 37 45

   * - User
     - Key
     - Use
   * - People
     - A personal key on the ``devcontainer-fnox`` volume
       (``~/.config/fnox/age.txt``), shared by every repository's container
     - ``fnox exec -- <command>``; ``fnox set NAME`` stores a secret
   * - CI
     - A key of the repository's own, as the GitHub secret ``FNOX_AGE_KEY``
     - A workflow step after ``./.github/actions/setup-fnox`` runs
       ``fnox exec -- <command>`` with ``FNOX_AGE_KEY`` in its ``env``
   * - AI agents
     - None of their own: they use fnox's MCP server (``.mcp.json``)
     - Its ``exec`` tool runs a command with the secrets listed under
       ``[mcp]`` in ``fnox.toml`` (none by default) and replaces their values
       in the output with ``[REDACTED]``

One-time setup
--------------

**Your key.** The first dev container you start creates it
(``.devcontainer/secrets-setup.sh``, run on container creation) and prints
its public key. It lives on a volume, not on the host, so it works the same
on every host OS. Back it up, e.g. in your password manager; to use a backed-up
key in a fresh volume, write it to ``~/.config/fnox/age.txt``.

**Each repository.** Add your public key (``age1...``) to ``recipients`` in
``fnox.toml``. For CI, create a key of the repository's own, add its public
key too, and store the private key as a GitHub secret; it then exists only
there:

.. code-block:: sh

   age-keygen -o ci.key              # prints the public key: add it to recipients
   gh secret set FNOX_AGE_KEY < ci.key
   rm ci.key
   fnox reencrypt -p age             # after every change to recipients

Another person is added the same way: their public key goes into
``recipients``, and someone who can already decrypt runs
``fnox reencrypt -p age``.

Use in a workflow
-----------------

``ci.yml`` runs only ``bazel test //:ci``, which needs no secrets. A workflow
of the project's own, e.g. for deploying, uses them:

.. code-block:: yaml

   steps:
     - uses: actions/checkout@v6
     - uses: ./.github/actions/setup-bazel
     - uses: ./.github/actions/setup-fnox
     - run: fnox exec -- bazel run //:deploy
       env:
         FNOX_AGE_KEY: ${{ secrets.FNOX_AGE_KEY }}

AI agents
---------

Agents get secrets only through the MCP server: ``fnox mcp`` from
``.mcp.json``, limited by ``[mcp]`` in ``fnox.toml`` (``tools = ["exec"]``,
``secrets`` lists what they may use). ``.claude/settings.json`` denies them
the ``fnox`` command and reading ``~/.config/fnox``. This keeps values out
of the conversation in normal use, but it is not isolation: the agent runs
as the same user and chooses the commands, and a command can transform and
send a value. Give agents narrowly scoped tokens (e.g. a fine-grained GitHub
token for one repository), and never load secrets into the shell an agent
is started from.
