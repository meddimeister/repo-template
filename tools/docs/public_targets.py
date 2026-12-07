"""The public targets: read from the root BUILD.bazel and project.bzl, rendered
as tables.

A public target is a `public(...)` call in the root BUILD.bazel (the
template's) or in project.bzl (the project's, called from the root
BUILD.bazel). Its `actual` is the private target behind it.
"""

import ast
import re
from dataclasses import dataclass

COMMANDS = ("build", "test", "run")


@dataclass
class PublicTarget:
    name: str
    actual: str
    command: str
    doc: str
    usage: str = ""

    @property
    def label(self):
        return "//:" + self.name

    @property
    def invocation(self):
        return " ".join(p for p in ("bazel", self.command, self.label, self.usage) if p)

    @property
    def actual_package(self):
        return canonical(self.actual).split(":")[0][2:]


def canonical(label):
    """//pkg -> //pkg:pkg, //pkg:t stays."""
    if ":" in label:
        return label
    return label + ":" + label.rstrip("/").rsplit("/", 1)[-1]


def parse(*texts):
    """The public(...) calls of the given files, by command, then in file order."""
    found = []
    for index, text in enumerate(texts):
        found += [((index, line), t) for line, t in _calls(text)]
    found.sort(key=lambda item: (COMMANDS.index(item[1].command), item[0]))
    return [t for _, t in found]


def _calls(text):
    found = []
    for node in ast.walk(ast.parse(text)):
        if not (isinstance(node, ast.Call) and getattr(node.func, "id", None) == "public"):
            continue
        kwargs = {}
        for kw in node.keywords:
            if not (isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str)):
                raise ValueError(f"line {node.lineno}: public() arguments must be string literals ({kw.arg})")
            kwargs[kw.arg] = kw.value.value
        found.append((node.lineno, PublicTarget(**kwargs)))
    return found


def rst_inline(text):
    return re.sub(r"`([^`]+)`", r"``\1``", text)


def markdown(targets):
    """A Markdown table, its columns padded as //:format.markdown pads them."""
    cells = [("Command", "What it does")] + [(f"`{t.invocation}`", t.doc) for t in targets]
    widths = [max(len(row[i]) for row in cells) for i in range(2)]
    rows = [f"| {a.ljust(widths[0])} | {b.ljust(widths[1])} |" for a, b in cells]
    rows.insert(1, f"| {'-' * widths[0]} | {'-' * widths[1]} |")
    return "\n".join(rows)


def rst(targets):
    lines = [".. list-table::", "   :header-rows: 1", "   :widths: 45 55", "", "   * - Command", "     - What it does"]
    for t in targets:
        lines += [f"   * - ``{t.invocation}``", f"     - {rst_inline(t.doc)}"]
    return "\n".join(lines)
