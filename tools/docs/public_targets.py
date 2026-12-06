"""The public targets: read from the root BUILD.bazel, rendered as tables.

A public target is a `public(...)` call in the root BUILD.bazel. Its `actual`
is the private target behind it.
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


def parse(build_file_text):
    """The public(...) calls of a BUILD file, by command, then in file order."""
    found = []
    for node in ast.walk(ast.parse(build_file_text)):
        if not (isinstance(node, ast.Call) and getattr(node.func, "id", None) == "public"):
            continue
        kwargs = {}
        for kw in node.keywords:
            if not (isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str)):
                raise ValueError(f"line {node.lineno}: public() arguments must be string literals ({kw.arg})")
            kwargs[kw.arg] = kw.value.value
        found.append((node.lineno, PublicTarget(**kwargs)))
    found.sort(key=lambda item: (COMMANDS.index(item[1].command), item[0]))
    return [t for _, t in found]


def rst_inline(text):
    return re.sub(r"`([^`]+)`", r"``\1``", text)


def markdown(targets):
    rows = ["| Command | What it does |", "| --- | --- |"]
    rows += [f"| `{t.invocation}` | {t.doc} |" for t in targets]
    return "\n".join(rows)


def rst(targets):
    lines = [".. list-table::", "   :header-rows: 1", "   :widths: 45 55", "",
             "   * - Command", "     - What it does"]
    for t in targets:
        lines += [f"   * - ``{t.invocation}``", f"     - {rst_inline(t.doc)}"]
    return "\n".join(lines)
