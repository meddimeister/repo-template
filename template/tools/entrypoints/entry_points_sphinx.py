"""Sphinx directive ``.. entry-points::``: the table of public entry points.

Reads the root BUILD.bazel (``entry_points_build_file`` in conf.py, relative to
the source directory; it must be an input of the Sphinx build) and renders the
same list as README.md and CLAUDE.md.
"""

import os

from docutils.parsers.rst import Directive
from docutils.statemachine import StringList
from docutils import nodes

import entry_points


class EntryPointsDirective(Directive):
    has_content = False

    def run(self):
        env = self.state.document.settings.env
        path = os.path.join(env.srcdir, env.config.entry_points_build_file)
        env.note_dependency(path)
        with open(path, encoding="utf-8") as f:
            table = entry_points.rst_table(entry_points.parse(f.read()))
        container = nodes.container()
        self.state.nested_parse(StringList(table.splitlines(), source=path), self.content_offset, container)
        return container.children


def setup(app):
    app.add_config_value("entry_points_build_file", "../BUILD.bazel", "env")
    app.add_directive("entry-points", EntryPointsDirective)
    return {"parallel_read_safe": True, "parallel_write_safe": True}
