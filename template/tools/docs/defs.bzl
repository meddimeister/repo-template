"""Public targets of the repository.

Every target a person or CI calls is public: declared in the root BUILD.bazel
with `public()`, and only there, and called as `bazel <command> //:<name>`.
All other targets are private. The public targets are rendered into
README.md, CLAUDE.md (`bazel run //:docs`) and the specification;
`bazel test //:docs.check` keeps them in sync.

The renderer reads the root BUILD.bazel as text, so every argument must be a
plain string literal.
"""

_COMMANDS = ["build", "test", "run"]

def public(name, actual, command, doc, usage = ""):  # @unused (usage is read from the source by public_targets.py)
    """Declares a public target: `bazel <command> //:<name>` runs `actual`.

    Args:
      name: the public name, called as //:<name>.
      actual: the private target behind it.
      command: "build", "test" or "run".
      doc: one line on what it does or produces (Markdown, `code` allowed).
      usage: optional arguments shown after the label, e.g. "-- update".
    """
    if command not in _COMMANDS:
        fail("public %s: command must be one of %s" % (name, _COMMANDS))
    if not doc:
        fail("public %s: doc is required" % name)

    # The private targets are covered by //... themselves; "manual" keeps the
    # public names out of wildcards so nothing is built or tested twice.
    # ci_suite() (//tools/ci:defs.bzl) finds them for //:ci by this macro's
    # name. (Not by a tag: on a test_suite, tags filter the tests it runs.)
    if command == "test":
        # bazel test does not follow an alias to a test; a suite of one does.
        native.test_suite(
            name = name,
            tests = [actual],
            tags = ["manual"],
            visibility = ["//visibility:public"],
        )
    else:
        native.alias(
            name = name,
            actual = actual,
            tags = ["manual"],
            visibility = ["//visibility:public"],
        )
