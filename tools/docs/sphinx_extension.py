"""Sphinx directives rendering the repository's own sources into the spec.

``.. public-targets::``  the public targets of the root BUILD.bazel and
                         project.bzl
``.. ci-pipeline::``     the CI jobs of .github/workflows/ci.yml (and of the
                         optional project.yml) as a diagram and a table, with
                         the public targets each job runs

The files must be inputs of the Sphinx build; their paths, relative to the
source directory, are ``docs_build_files``, ``docs_ci_workflow`` and
``docs_project_workflow`` in conf.py.
"""

import os

from docutils import nodes
from docutils.parsers.rst import Directive
from docutils.statemachine import StringList

import ci_pipeline
import public_targets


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


class CiPipeline(_Generated):
    def run(self):
        env = self.state.document.settings.env
        public = self.public()
        docdir = os.path.dirname(env.doc2path(env.docname))
        style = os.path.relpath(os.path.join(env.srcdir, "diagrams", "style.iuml"), docdir)
        rst = self.workflow(env, env.config.docs_ci_workflow, public, style, "The CI pipeline")
        project = env.config.docs_project_workflow
        if os.path.exists(os.path.join(env.srcdir, project)):
            rst += ["", ".. rubric:: Project workflow", "",
                    "The project's own jobs, in ``.github/workflows/project.yml``:", ""]
            rst += self.workflow(env, project, public, style, "The project workflow")
        return self.emit("\n".join(rst), env.config.docs_ci_workflow)

    def workflow(self, env, relpath, public, style, title):
        path, text = _read(env, relpath)
        jobs, errors = ci_pipeline.parse(text, public, relpath)
        if errors:
            raise self.error("\n".join(errors))
        name = os.path.normpath(relpath)
        while name.startswith("../"):
            name = name[3:]
        diagram = ci_pipeline.plantuml(jobs, style).splitlines()
        rst = [".. uml::", f"   :caption: {title}, generated from {name}",
               "   :align: center", ""] + ["   " + line for line in diagram]
        return rst + ["", ci_pipeline.rst(jobs)]


def setup(app):
    app.add_config_value("docs_build_files", ["../BUILD.bazel", "../project.bzl"], "env")
    app.add_config_value("docs_ci_workflow", "../.github/workflows/ci.yml", "env")
    app.add_config_value("docs_project_workflow", "../.github/workflows/project.yml", "env")
    app.add_directive("public-targets", PublicTargets)
    app.add_directive("ci-pipeline", CiPipeline)
    return {"parallel_read_safe": True, "parallel_write_safe": True}
