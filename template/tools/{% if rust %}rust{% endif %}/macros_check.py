"""Fails when project code declares Rust targets without the template's macros.

macros_check.py <rlocationpath of a Starlark file>...

Rust code built with rules_rust directly (rust_library, rust_binary,
rust_test, ...) would escape the checks of //:rust.quality, which cover the
targets of rust_component and rust_integration_test (//tools/api:rust.bzl)
only. The template's own files (tools/, third_party/) may load rules_rust.
"""

import re
import sys

from tools.sources.tree import files

RULES_RUST = re.compile(r"""load\(\s*"@rules_rust//rust:(defs\.bzl|rust_\w+\.bzl)"(.*?)\)""", re.S)
TEMPLATE = ("tools/", "third_party/", "MODULE.bazel")


def main(argv):
    findings = []
    for path, readable in sorted(files(argv[1:]).items()):
        if path.startswith(TEMPLATE):
            continue
        text = readable.read_text(encoding="utf-8")
        for match in RULES_RUST.finditer(text):
            line = text.count("\n", 0, match.start()) + 1
            findings.append(
                f"{path}:{line}: loads rules_rust directly; declare Rust code with rust_component or "
                "rust_integration_test from //tools/api:rust.bzl, so //:rust.quality checks it"
            )
    for finding in findings:
        print("FAIL  " + finding)
    print(f"Rust targets through the template's macros only: {len(findings)} finding(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
