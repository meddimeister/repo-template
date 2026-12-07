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
    "tools.sphinx.plantuml_images",  # diagrams for the PDF build
    "tools.sphinx.reproducible_pdf",  # fixed PDF timestamp
    "tools.sphinx.needs_compat",  # sphinx-needs, reproducible and printable
    "tools.docs.sphinx_extension",  # .. public-targets::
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

# --- Traceability (sphinx-needs) -------------------------------------------------
# Use cases, requirements, decisions and tests are "needs": objects with a fixed
# ID that link to each other. sphinx-needs renders them, checks every link and
# warns (so fails the build) where the trace has a gap.
#
#   test --verifies--> req --satisfies--> uc
#                       ^
#   dec ---affects------+  (or a use case)
needs_types = [
    {
        "directive": "uc",
        "title": "Use case",
        "prefix": "UC-",
        "color": "#E8F0FE",
        "style": "usecase",
        "id_regex": r"^UC-[A-Z][A-Z0-9]*(-[A-Z0-9]+)*$",
    },
    {
        "directive": "req",
        "title": "Requirement",
        "prefix": "REQ-",
        "color": "#FFF4D6",
        "style": "rectangle",
        "id_regex": r"^REQ-[A-Z]+-[A-Z][A-Z0-9]*(-[A-Z0-9]+)*$",
    },
    {
        "directive": "dec",
        "title": "Decision",
        "prefix": "DEC-",
        "color": "#E6F4EA",
        "style": "card",
        "id_regex": r"^DEC-[A-Z][A-Z0-9]*(-[A-Z0-9]+)*$",
    },
    {
        "directive": "test",
        "title": "Test",
        "prefix": "TEST-",
        "color": "#F1F3F4",
        "style": "file",
        "id_regex": r"^TEST-[A-Z][A-Z0-9]*(-[A-Z0-9]+)*$",
    },
]
needs_id_required = True
needs_id_regex = r"^[A-Z]+(-[A-Z0-9]+)+$"

needs_fields = {
    "actor": {"description": "Use case: who acts", "nullable": True},
    "rationale": {"description": "Requirement: why it is needed", "nullable": True},
    "verification": {"description": "Requirement: how it is verified", "nullable": True},
}

needs_links = {
    "satisfies": {"incoming": "satisfied by", "outgoing": "satisfies", "target_types": ["uc"]},
    "affects": {"incoming": "affected by", "outgoing": "affects", "target_types": ["uc", "req"]},
    "verifies": {"incoming": "verified by", "outgoing": "verifies", "target_types": ["req"]},
}

# Gaps in the trace. Each failing need is reported by name.
needs_warnings = {
    "requirement without use case": "type == 'req' and not satisfies",
}
needs_warnings_always_warn = True

# needs.json (//spec:needs, written by the HTML build) without build timestamps.
needs_reproducible_json = True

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
