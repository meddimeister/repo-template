"""Sphinx configuration for the repo-template specification."""

project = "repo-template"
author = "repo-template contributors"
copyright = "2026, " + author
version = "0.1"
release = "0.1.0-draft"

extensions = [
    "sphinx.ext.todo",
    "sphinx.ext.autosectionlabel",
    "sphinxcontrib.plantuml",
    "plantuml_images",  # //tools/sphinx: diagrams for the PDF build
    "reproducible_pdf",  # //tools/sphinx: fixed PDF timestamp
    "typsphinx",
]

# Prefix section labels with the document name so headings may repeat.
autosectionlabel_prefix_document = True

# Show ``.. todo::`` items while the concept is being worked out.
todo_include_todos = True
# The todo list links back to each item instead of printing its file path,
# which would be an absolute (and changing) Bazel sandbox path.
todo_link_only = True

numfig = True
root_doc = "index"
exclude_patterns = ["_build"]

# PlantUML: rendered as SVG. The command itself is injected by the Bazel rule.
plantuml_output_format = "svg_img"
plantuml_latex_output_format = "pdf"

# --- HTML ----------------------------------------------------------------------
html_theme = "sphinx_book_theme"
html_title = f"{project} specification {release}"
html_static_path = []
html_last_updated_fmt = None  # keep the output reproducible

# Options per theme, so the theme can be switched (also with -D html_theme=...)
# without unknown-option warnings failing the build. Every theme opens in
# light mode where it supports that.
_THEME_OPTIONS = {
    "sphinx_book_theme": {
        "show_toc_level": 2,  # in-page contents in the right sidebar
        "use_download_button": False,  # offers the .rst source, not the PDF
        "use_fullscreen_button": False,
    },
    "pydata_sphinx_theme": {
        "show_toc_level": 2,
        "navigation_with_keys": False,
    },
}
# pydata-based themes (book, pydata): start in light mode.
_THEME_CONTEXT = {
    "sphinx_book_theme": {"default_mode": "light"},
    "pydata_sphinx_theme": {"default_mode": "light"},
}


def _apply_theme_options(app, config):
    config.html_theme_options = _THEME_OPTIONS.get(config.html_theme, {})
    config.html_context = _THEME_CONTEXT.get(config.html_theme, {})


def setup(app):
    app.connect("config-inited", _apply_theme_options)

# --- PDF (Typst) -----------------------------------------------------------------
# Layout lives in _typst/base.typ (picked up automatically). _typst/deps.typ
# replaces typsphinx's default package imports, which Typst would download
# at build time, with plain-Typst equivalents styled to match.
typst_documents = [(root_doc, "spec.typ", project, author, "typst")]
typst_dependencies = "_typst/deps.typ"
typst_use_mitex = False
