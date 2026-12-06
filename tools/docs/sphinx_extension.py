"""Sphinx directives rendering the repository's own sources into the spec.

``.. public-targets::``  the public targets of the root BUILD.bazel
``.. ci-pipeline::``     the CI jobs of .github/workflows/ci.yml as a diagram
                         and a table, with the public targets each job runs

Both files must be inputs of the Sphinx build; their paths, relative to the
source directory, are ``docs_build_file`` and ``docs_ci_workflow`` in conf.py.
"""

import os

from docutils import nodes
from docutils.parsers.rst import Directive
from docutils.statemachine import StringList

import ci_pipeline
import public_targets


def _read(env, option):
    path = os.path.join(env.srcdir, getattr(env.config, option))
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
        _, text = _read(env, "docs_build_file")
        return public_targets.parse(text)


class PublicTargets(_Generated):
    def run(self):
        env = self.state.document.settings.env
        return self.emit(public_targets.rst(self.public()), env.config.docs_build_file)


class CiPipeline(_Generated):
    def run(self):
        env = self.state.document.settings.env
        path, text = _read(env, "docs_ci_workflow")
        jobs, errors = ci_pipeline.parse(text, self.public(), env.config.docs_ci_workflow)
        if errors:
            raise self.error("\n".join(errors))
        docdir = os.path.dirname(env.doc2path(env.docname))
        style = os.path.relpath(os.path.join(env.srcdir, "diagrams", "style.iuml"), docdir)
        diagram = ci_pipeline.plantuml(jobs, style).splitlines()
        rst = [".. uml::", "   :caption: The CI pipeline, generated from .github/workflows/ci.yml",
               "   :align: center", ""] + ["   " + line for line in diagram]
        rst += ["", ci_pipeline.rst(jobs)]
        return self.emit("\n".join(rst), path)


def setup(app):
    app.add_config_value("docs_build_file", "../BUILD.bazel", "env")
    app.add_config_value("docs_ci_workflow", "../.github/workflows/ci.yml", "env")
    app.add_directive("public-targets", PublicTargets)
    app.add_directive("ci-pipeline", CiPipeline)
    return {"parallel_read_safe": True, "parallel_write_safe": True}
