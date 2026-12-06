"""Reads the entry points from the root BUILD.bazel and renders them.

Used by the documentation check (docs.py) and the Sphinx directive
(entry_points_sphinx.py), so README.md, CLAUDE.md and the specification show
the same list.
"""

import ast
import re
from dataclasses import dataclass

COMMANDS = ("build", "test", "run")
BEGIN = "<!-- entry-points:begin (generated from BUILD.bazel by `bazel run //:entry_points.update`; do not edit) -->"
END = "<!-- entry-points:end -->"


@dataclass
class EntryPoint:
    name: str
    actual: str
    command: str
    doc: str
    usage: str = ""

    @property
    def invocation(self):
        return " ".join(p for p in ("bazel", self.command, "//:" + self.name, self.usage) if p)


def parse(build_file_text):
    """The entry_point(...) calls of a BUILD file, in command order, then file order."""
    found = []
    for node in ast.walk(ast.parse(build_file_text)):
        if not (isinstance(node, ast.Call) and getattr(node.func, "id", None) == "entry_point"):
            continue
        kwargs = {}
        for kw in node.keywords:
            if not (isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str)):
                raise ValueError(f"line {node.lineno}: entry_point arguments must be string literals ({kw.arg})")
            kwargs[kw.arg] = kw.value.value
        found.append((node.lineno, EntryPoint(**kwargs)))
    found.sort(key=lambda item: (COMMANDS.index(item[1].command), item[0]))
    return [ep for _, ep in found]


def markdown_table(entry_points):
    rows = ["| Command | What it does |", "| --- | --- |"]
    rows += [f"| `{ep.invocation}` | {ep.doc} |" for ep in entry_points]
    return "\n".join(rows)


def markdown_block(entry_points):
    return f"{BEGIN}\n{markdown_table(entry_points)}\n{END}"


def _rst_inline(text):
    return re.sub(r"`([^`]+)`", r"``\1``", text)


def rst_table(entry_points):
    lines = [".. list-table::", "   :header-rows: 1", "   :widths: 45 55", "",
             "   * - Command", "     - What it does"]
    for ep in entry_points:
        lines += [f"   * - ``{ep.invocation}``", f"     - {_rst_inline(ep.doc)}"]
    return "\n".join(lines)
