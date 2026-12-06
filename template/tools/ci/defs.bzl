"""The CI target: everything public must build, every public test must pass.

ci_suite() is called in the root BUILD.bazel after all public targets are
declared (the template's and the project's, from project.bzl). It collects
them as the targets the public() macro generated: public tests run, public build and run
targets must build. `bazel test //:ci` is the whole CI, locally and on
GitHub.
"""

load("@bazel_skylib//rules:build_test.bzl", "build_test")

def ci_suite(name, extra_builds = []):
    """Declares the test suite behind //:ci.

    Args:
      name: the suite's name (private; public as //:ci).
      extra_builds: further private targets that must build (e.g. diagrams).
    """
    tests = []
    builds = list(extra_builds)
    for rule in native.existing_rules().values():
        if rule.get("generator_function") != "public":
            continue
        if rule["kind"] == "test_suite":
            # The tests behind it: a suite tagged "manual" is skipped when
            # nested in another suite.
            tests.extend(rule["tests"])
        elif rule["kind"] == "alias":
            builds.append(rule["actual"])
    build_test(
        name = name + ".build",
        targets = builds,
        tags = ["manual"],
    )
    native.test_suite(
        name = name,
        tests = tests + [":" + name + ".build"],
        tags = ["manual"],
    )
