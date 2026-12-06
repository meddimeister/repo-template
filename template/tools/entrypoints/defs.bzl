"""Public entry points of the repository.

Every target a person or CI calls is declared in the root BUILD.bazel with
`entry_point`, and only there: `bazel <command> //:<name>`. The declarations
are rendered into README.md, CLAUDE.md (`bazel run //:entry_points.update`)
and the specification; `bazel test //:entry_points.test` keeps them in sync.

The renderer reads the root BUILD.bazel as text, so every argument must be a
plain string literal.
"""

_COMMANDS = ["build", "test", "run"]

def entry_point(name, actual, command, doc, usage = ""):
    """Declares a public entry point: an alias to the plumbing target.

    Args:
      name: the entry point, called as //:<name>.
      actual: the plumbing target it runs.
      command: "build", "test" or "run".
      doc: one line on what it does or produces (Markdown, `code` allowed).
      usage: optional arguments shown after the label, e.g. "-- update".
    """
    if command not in _COMMANDS:
        fail("entry_point %s: command must be one of %s" % (name, _COMMANDS))
    if not doc:
        fail("entry_point %s: doc is required" % name)
    # The plumbing targets are covered by //... themselves; "manual" keeps the
    # entry points out of wildcards so nothing is built or tested twice.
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
