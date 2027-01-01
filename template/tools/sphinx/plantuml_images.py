"""Make sphinxcontrib-plantuml diagrams work with builders it does not support.

sphinxcontrib-plantuml only knows how to emit diagrams for the html, latex and
a few other builders. Builders that read the doctree directly, such as
typsphinx's PDF builder, would silently drop every ``.. uml::`` diagram.

For those builders this extension renders each diagram to PNG up front and
replaces the plantuml node with a plain image node, which every builder
understands. Captions, alignment and figure numbering are kept, because the
plantuml directive already wraps the node in a standard figure.
"""

import os
import re
import shutil

from docutils import nodes
from sphinxcontrib.plantuml import plantuml, render_plantuml

# Builders that sphinxcontrib-plantuml handles itself.
_NATIVE_BUILDERS = {"html", "latex", "text", "confluence", "singleconfluence"}

# Builders without SVG support get PNGs rendered at 3x PlantUML's native
# 96 dpi so they stay sharp on paper. PlantUML does not record the dpi in the
# file and PDF builders then assume 72 dpi, so scale to 72 / 288 = 25% to get
# the diagram's natural size back.
_DPI = 288
_SCALE = 72 / _DPI
_STARTUML = re.compile(r"^(\s*@startuml\b.*)$", re.MULTILINE)


class _Renderer:
    """The minimal 'translator' render_plantuml() expects: just .builder."""

    def __init__(self, builder):
        self.builder = builder


# Builders that can embed SVG get vector diagrams instead of PNG.
_SVG_BUILDERS = {"typst", "typstpdf"}

# Diagrams that do not !include style.iuml would otherwise ask for PlantUML's
# generic "SansSerif", which PDF engines resolve differently from browsers.
# DejaVu Sans is what PlantUML measures text with in the dev container.
_FONT = 'skinparam defaultFontName "DejaVu Sans"'


def _relative_folders(app, doctree):
    """Names each diagram's folder from the document root. Sphinx follows the
    sandbox's links into the checkout, whose path would end up in the
    pictures' names and make the output depend on where the checkout lies."""
    checkout = os.path.dirname(os.path.realpath(os.path.join(app.confdir, "conf.py")))
    for node in doctree.findall(plantuml):
        folder = os.path.realpath(os.path.join(app.srcdir, node["incdir"]))
        for root in (os.path.realpath(app.srcdir), checkout):
            if os.path.commonpath([root, folder]) == root:
                node["incdir"] = os.path.relpath(folder, root)
                break


def _replace_diagrams(app, doctree, docname):
    if app.builder.format in _NATIVE_BUILDERS:
        return
    svg = app.builder.name in _SVG_BUILDERS
    renderer = _Renderer(app.builder)
    for node in list(doctree.findall(plantuml)):
        prelude = _FONT if svg else f"{_FONT}\nskinparam dpi {_DPI}"
        node["uml"] = _STARTUML.sub(lambda m, prelude=prelude: m.group(1) + "\n" + prelude, node["uml"])
        _, rendered = render_plantuml(renderer, node, "svg" if svg else "png")
        # Builders resolve image paths like Sphinx does for converted images:
        # under <doctreedir>/images, not the output directory.
        outfname = os.path.join(app.doctreedir, "images", os.path.basename(rendered))
        os.makedirs(os.path.dirname(outfname), exist_ok=True)
        shutil.copyfile(rendered, outfname)
        image = nodes.image(uri=outfname, candidates={"*": outfname})
        for key in ("width", "height", "align", "alt"):
            if key in node:
                image[key] = node[key]
        if not svg:
            image["scale"] = round(node.get("scale", 100) * _SCALE)
        node.replace_self(image)


def setup(app):
    app.setup_extension("sphinxcontrib.plantuml")
    app.connect("doctree-read", _relative_folders)
    # Late, so diagrams other extensions create while resolving the doctree
    # (e.g. sphinx-needs' needflow, at the default priority 500) are included.
    app.connect("doctree-resolved", _replace_diagrams, priority=700)
    return {"parallel_read_safe": True, "parallel_write_safe": True}
