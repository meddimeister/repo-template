"""Sphinx directives rendering the repository's own sources into the spec.

``.. public-targets::``  the public targets of the root BUILD.bazel and
                         project.bzl

The files must be inputs of the Sphinx build; their paths, relative to the
source directory, are ``docs_build_files`` in conf.py.
"""

import os

from docutils import nodes
from docutils.parsers.rst import Directive
from docutils.statemachine import StringList

from tools.docs import public_targets


def _read(env, relpath):
    path = os.path.join(env.srcdir, relpath)
    env.note_dependency(path)
    with open(path, encoding="utf-8") as f:
        return path, f.read()


class _Generated(Directive):
    has_content = False

    def emit(self, text, source):
        container = nodes.container()
        self.state.nested_parse(StringList(text.splitlines(), source=source), self.content_offset, container)
        return container.children

    def public(self):
        env = self.state.document.settings.env
        return public_targets.parse(*(_read(env, f)[1] for f in env.config.docs_build_files))


class PublicTargets(_Generated):
    def run(self):
        env = self.state.document.settings.env
        return self.emit(public_targets.rst(self.public()), env.config.docs_build_files[0])


def setup(app):
    app.add_config_value("docs_build_files", ["../BUILD.bazel", "../project.bzl"], "env")
    app.add_directive("public-targets", PublicTargets)
    return {"parallel_read_safe": True, "parallel_write_safe": True}
