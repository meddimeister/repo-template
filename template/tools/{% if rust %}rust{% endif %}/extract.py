"""Reads the Rust files of one component into its code model (JSON).

extract.py --out <code.json> --label <label> --crate <name> --design <COMP-ID>
           --root <crate root file> [--unit <file>]... [--component-test <file>]...
           [--integration-test <file>]...

The code model is what the checks, the specification and the report know
about the code: per file its role, unit, size and complexity, its functions
and its tests with their level and trace links. It is read with tree-sitter's
Rust grammar, so it sees the code as the compiler does, not as text.

Trace tags are lines in documentation comments:

  //! Unit: UNIT-<NAME>             a source file: the unit it implements
  /// Verifies: <ID>[, <ID>]...     a test: what it verifies
  /// Implements: <ID>[, <ID>]...   any item: the mitigations or controls it
                                    implements (MIT-..., CTRL-...)
  /// Coverage-exempt: <FM-ID>      a function: left out of coverage, as the
                                    failure mode's argument justifies

Roles of files: a source file with functions is a unit; one without (module
declarations, re-exports) is structural; files under src/multi_unit_tests/
hold multi-unit tests; a program's main file is the program (thin glue,
verified by integration tests); component and integration test files come
from the Bazel macros (//tools/api:rust.bzl).
"""

import argparse
import json
import re
import sys
from pathlib import PurePosixPath

import tree_sitter_rust
from tree_sitter import Language, Parser

RUST = Language(tree_sitter_rust.language())

TAG = re.compile(r"^\s*(Unit|Verifies|Implements|Coverage-exempt):\s*(.*?)\s*$")
ID = re.compile(r"[A-Z]+(?:-[A-Z0-9]+)+")
MULTI_UNIT_DIR = "multi_unit_tests"

# Nodes that add a decision (cyclomatic complexity: decisions + 1). The `?`
# operator is not counted, as in clippy's cognitive complexity.
DECISIONS = {"if_expression", "while_expression", "for_expression"}


def text(node):
    return node.text.decode("utf-8")


def doc_lines(node, inner=False):
    """The documentation comment lines that belong to an item node.

    Outer docs (///) precede the item, attributes may stand between; inner
    docs (//!) are the first comments of a file.
    """
    lines = []
    if inner:
        for child in node.children:
            if child.type == "line_comment" and text(child).startswith("//!"):
                lines.append(text(child)[3:])
            elif child.type not in ("line_comment", "block_comment", "attribute_item", "inner_attribute_item"):
                break
        return lines
    sibling = node.prev_named_sibling
    while sibling is not None and sibling.type in ("line_comment", "attribute_item"):
        if sibling.type == "line_comment":
            comment = text(sibling)
            if not comment.startswith("///"):
                break
            lines.insert(0, comment[3:])
        sibling = sibling.prev_named_sibling
    return lines


def attributes(node):
    """The outer attributes (#[...]) right before an item node, as text."""
    found = []
    sibling = node.prev_named_sibling
    while sibling is not None and sibling.type in ("line_comment", "attribute_item"):
        if sibling.type == "attribute_item":
            found.append(text(sibling))
        sibling = sibling.prev_named_sibling
    return found


def tags(lines):
    """{tag: [IDs]} of the trace tags in documentation lines."""
    found = {}
    for line in lines:
        match = TAG.match(line)
        if match:
            found.setdefault(match.group(1), []).extend(ID.findall(match.group(2)))
    return found


def is_test(attrs):
    return any(re.fullmatch(r"#\[\s*(\w+::)*test\s*\]", a.replace(" ", "")) for a in attrs)


def is_cfg_test(attrs):
    return any(a.replace(" ", "") == "#[cfg(test)]" for a in attrs)


def complexity(body):
    """Cyclomatic complexity of a function body: 1 + its decisions.

    Closures count towards the function they are written in; nested functions
    are measured on their own.
    """
    count = 1
    stack = [body]
    while stack:
        node = stack.pop()
        if node.type == "function_item" and node is not body:
            continue
        if node.type in DECISIONS:
            count += 1
        elif node.type == "match_block":
            arms = [c for c in node.named_children if c.type == "match_arm"]
            count += max(len(arms) - 1, 0)
        elif node.type == "match_pattern" and node.child_by_field_name("condition") is not None:
            count += 1
        elif node.type in ("binary_expression", "let_chain"):
            count += sum(1 for c in node.children if c.type in ("&&", "||"))
        stack.extend(node.children)
    return count


def code_lines(source, skip_ranges):
    """Lines of code: not blank, not only a comment, not in skip_ranges."""
    count = 0
    for number, line in enumerate(source.splitlines(), start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith(("//", "/*", "*")):
            continue
        if any(start <= number <= end for start, end in skip_ranges):
            continue
        count += 1
    return count


def module_path(path, root):
    """The module path of a file in its crate (src/a/b.rs: a::b)."""
    rel = PurePosixPath(path).relative_to(PurePosixPath(root).parent)
    parts = list(rel.with_suffix("").parts)
    if parts and parts[-1] in ("mod", "lib", "main"):
        parts = parts[:-1]
    if PurePosixPath(path) == PurePosixPath(root):
        parts = []
    return "::".join(parts)


class FileReader:
    """Walks one parsed file and collects its functions, tests and attributes."""

    def __init__(self, path, role, module, level):
        self.path, self.role, self.module, self.level = path, role, module, level
        self.functions, self.tests, self.test_ranges = [], [], []
        self.expects, self.problems = [], []

    def walk(self, node, mods, in_test):
        for child in node.named_children:
            if child.type in ("attribute_item", "inner_attribute_item"):
                self.attribute(child)
            if child.type == "mod_item":
                body = child.child_by_field_name("body")
                name = text(child.child_by_field_name("name"))
                test_mod = in_test or is_cfg_test(attributes(child))
                if test_mod:
                    self.test_ranges.append((child.start_point[0] + 1, child.end_point[0] + 1))
                if body is not None:
                    self.walk(body, [*mods, name], test_mod)
            elif child.type == "function_item":
                self.function(child, mods, in_test)
            elif child.type in ("impl_item", "trait_item"):
                body = child.child_by_field_name("body")
                if body is not None:
                    self.walk(body, mods, in_test)

    def attribute(self, node):
        content = text(node).replace(" ", "")
        if content.startswith(("#[allow(", "#![allow(")):
            self.problems.append(f"{self.path}:{node.start_point[0] + 1}: #[allow] instead of #[expect(..., reason)]")
        match = re.match(r'#!?\[expect\((.*),reason="(.*)"\)\]$', content, re.S)
        if content.startswith(("#[expect(", "#![expect(")):
            self.expects.append(
                {
                    "line": node.start_point[0] + 1,
                    "lints": match.group(1) if match else content,
                    "reason": ID.findall(match.group(2))[:1] if match else [],
                }
            )

    def function(self, node, mods, in_test):
        name = text(node.child_by_field_name("name"))
        found = tags(doc_lines(node))
        attrs = attributes(node)
        body = node.child_by_field_name("body")
        start, end = node.start_point[0] + 1, node.end_point[0] + 1
        if is_test(attrs):
            path = "::".join(p for p in [self.module, *mods, name] if p)
            level = ("unit" if in_test else None) if self.role in ("unit", "program") else self.level
            if level is None:
                self.problems.append(f"{self.path}:{start}: test {name} outside a #[cfg(test)] module")
            self.tests.append(
                {"name": path, "function": name, "line": start, "level": level, "verifies": found.get("Verifies", [])}
            )
            return
        if in_test:
            return  # test helpers count neither as code nor as tests
        self.functions.append(
            {
                "name": "::".join(p for p in [*mods, name] if p),
                "line": start,
                "end": end,
                "complexity": complexity(body) if body is not None else 1,
                "implements": found.get("Implements", []),
                "coverage_exempt": found.get("Coverage-exempt", []),
            }
        )
        if body is not None:
            self.walk(body, mods, in_test)  # nested functions


def read_file(path, role, root, parser):
    source = open(path, encoding="utf-8").read()
    tree = parser.parse(source.encode("utf-8"))
    module = module_path(path, root) if role in ("unit", "multi_unit_test") else ""
    in_test = role not in ("unit", "program")
    level = {"multi_unit_test": "multi-unit", "component_test": "component", "integration_test": "integration"}.get(
        role
    )
    reader = FileReader(path, role, module, level)
    reader.walk(tree.root_node, [], in_test)
    file_tags = tags(doc_lines(tree.root_node, inner=True))
    units = file_tags.get("Unit", [])
    item_implements = sorted({i for f in reader.functions for i in f["implements"]})
    for item in tree.root_node.named_children:
        if item.type in ("struct_item", "enum_item", "trait_item", "impl_item", "const_item", "static_item"):
            item_implements = sorted(set(item_implements) | set(tags(doc_lines(item)).get("Implements", [])))
    if role == "unit" and not reader.functions:
        role = "structural"
    if role == "unit" and len(units) != 1:
        reader.problems.append(
            f"{path}: a unit names exactly one design item (//! Unit: UNIT-...), found {units or 'none'}"
        )
    if role != "unit" and units:
        reader.problems.append(f"{path}: {role.replace('_', ' ')} file names a unit; only files with code are units")
    return {
        "path": path,
        "role": role,
        "module": module,
        "unit": units[0] if role == "unit" and len(units) == 1 else None,
        "lines": code_lines(source, reader.test_ranges) if role in ("unit", "program") else 0,
        "complexity": sum(f["complexity"] for f in reader.functions),
        "functions": reader.functions,
        "implements": item_implements,
        "tests": reader.tests,
        "test_ranges": reader.test_ranges,
        "expects": reader.expects,
        "problems": reader.problems,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--label", required=True)
    parser.add_argument("--kind", required=True, choices=["component", "integration_test"])
    parser.add_argument("--crate", default="")
    parser.add_argument("--design", default="")
    parser.add_argument("--root", default="")
    parser.add_argument("--unit", action="append", default=[])
    parser.add_argument("--program", action="append", default=[])
    parser.add_argument("--component-test", action="append", default=[])
    parser.add_argument("--integration-test", action="append", default=[])
    args = parser.parse_args()

    ts = Parser(RUST)
    files = []
    for role, paths in [
        ("unit", args.unit),
        ("program", args.program),
        ("component_test", args.component_test),
        ("integration_test", args.integration_test),
    ]:
        for path in sorted(paths):
            if role == "unit" and MULTI_UNIT_DIR in PurePosixPath(path).parts:
                files.append(read_file(path, "multi_unit_test", args.root, ts))
            else:
                files.append(read_file(path, role, args.root, ts))
    model = {
        "label": args.label,
        "kind": args.kind,
        "crate": args.crate,
        "design": args.design,
        "files": files,
    }
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(model, f, indent=1, sort_keys=True)
        f.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
