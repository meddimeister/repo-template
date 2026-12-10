"""Public targets of the repository and the suites over them.

Every target a person or CI calls is public: declared with `public()` in the
root BUILD.bazel (the template's) or in project.bzl (the project's), and
called as `bazel <command> //:<name>`. All other targets are private. The
public targets are rendered into README.md, CLAUDE.md (`bazel run //:docs`)
and the specification; `bazel test //:docs.check` keeps them in sync.

`public_suites()`, called in the root BUILD.bazel after all public targets,
collects them into the suites behind //:ci, //:lint and //:format. The root package
holds public targets only, so every alias and test_suite in it is one.

The renderer reads the root BUILD.bazel and project.bzl as text, so every
argument of `public()` must be a plain string literal.
"""

load("@bazel_skylib//rules:build_test.bzl", "build_test")
load("@rules_python//python:py_binary.bzl", "py_binary")

_COMMANDS = ["build", "test", "run"]

# Prefix of the public tests that //:lint runs.
_LINT_PREFIX = "lint."

# Prefix of the public run targets that //:format runs.
_FORMAT_PREFIX = "format."

def public(name, actual, command, doc, usage = ""):  # @unused (usage is read from the source by public_targets.py)
    """Declares a public target: `bazel <command> //:<name>` runs `actual`.

    A public test named `lint.<type>` is also run by //:lint, a public run
    target named `format.<type>` by //:format.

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
    if command == "test":
        # bazel test does not follow an alias to a test; a suite of one does.
        # (No further tags: on a test_suite, tags filter the tests it runs.)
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
            tags = ["manual", command],
            visibility = ["//visibility:public"],
        )

def _target_set_impl(ctx):
    return [DefaultInfo(files = depset(transitive = [t[DefaultInfo].files for t in ctx.attr.targets]))]

target_set = rule(
    implementation = _target_set_impl,
    doc = "A set of targets, as one label: its files are theirs. For checks over many targets.",
    attrs = {
        "targets": attr.label_list(),
    },
)

# It declares several suites with fixed names, so it takes no name.
def public_suites(extra_builds = [], not_in_graph = [], checks_visibility = []):  # buildifier: disable=unnamed-macro
    """Declares the suites over the public targets declared so far.

    Call it after every public target (the template's and project.bzl's):

      ci.all        the suite behind //:ci: every public test, and
      ci.all.build  a build test of every public build and run target and
                    extra_builds
      lint.all      the suite behind //:lint: every public test lint.<type>
      format.all    the binary behind //:format: runs every public run
                    target format.<type>, one after the other
      ci.graph      every target ci.all covers, except the public tests
                    named in not_in_graph (checks over the build graph)
      ci.outputs    every public build target and extra_builds (checks over
                    the build outputs)

    Args:
      extra_builds: further private targets that must build (e.g. diagrams).
      not_in_graph: public tests left out of ci.graph: the checks over it.
      checks_visibility: packages that may use ci.graph and ci.outputs.
    """
    tests, lints, formats, graph = [], [], [], list(extra_builds)
    builds, outputs = list(extra_builds), list(extra_builds)
    for rule in native.existing_rules().values():
        if "manual" not in rule["tags"]:
            continue
        if rule["kind"] == "test_suite":
            tests.extend(rule["tests"])
            if rule["name"].startswith(_LINT_PREFIX):
                lints.extend(rule["tests"])
            if rule["name"] not in not_in_graph:
                graph.extend(rule["tests"])
        elif rule["kind"] == "alias":
            builds.append(rule["actual"])
            graph.append(rule["actual"])
            if "build" in rule["tags"]:
                outputs.append(rule["actual"])
            if "run" in rule["tags"] and rule["name"].startswith(_FORMAT_PREFIX):
                formats.append(rule["actual"])

    if not lints:
        # An empty list would mean every test in this package.
        fail("public_suites: no public test named %s<type>" % _LINT_PREFIX)
    native.test_suite(
        name = "lint.all",
        tests = lints,
        tags = ["manual"],
    )
    py_binary(
        name = "format.all",
        srcs = [Label("//tools/public:run_all.py")],
        args = ["$(rlocationpath %s)" % f for f in formats],
        data = formats,
        main = Label("//tools/public:run_all.py"),
        tags = ["manual"],
        deps = [Label("@rules_python//python/runfiles")],
    )
    native.test_suite(
        name = "ci.all",
        tests = tests + [":ci.all.build"],
        tags = ["manual"],
    )
    build_test(
        name = "ci.all.build",
        targets = builds,
        tags = ["manual"],
    )
    target_set(
        name = "ci.graph",
        targets = graph,
        tags = ["manual"],
        testonly = True,
        visibility = checks_visibility,
    )
    target_set(
        name = "ci.outputs",
        targets = outputs,
        tags = ["manual"],
        testonly = True,  # a public build target may build on tests (e.g. a report)
        visibility = checks_visibility,
    )
