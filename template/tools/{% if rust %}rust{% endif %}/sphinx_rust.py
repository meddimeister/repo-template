"""Sphinx extension of the Rust quality process: its needs and the code's.

Adds the need types of the design, the safety analysis and the cybersecurity
analysis, and imports the needs of the code (code files and tests, written by
needs.py from the code models) through the import key ``rust_code``:

  comp    COMP-   component (crate)          satisfies --> req
  unit    UNIT-   unit (Rust file)           belongs_to --> comp
  fm      FM-     failure mode               affects --> comp, unit
                                             (:argument: closes it by low complexity)
  mit     MIT-    mitigation                 mitigates --> fm
  threat  THR-    threat                     affects --> comp; :category:
                                             (:not_applicable: closes it)
  ctrl    CTRL-   security control           mitigates --> threat
  impl    CODE-   a Rust file (generated)    implements --> unit, mit, ctrl
  test    TEST-   tests also verify units, components, mitigations, controls

conf.py lists the extension when the copier answer rust is on; spec/BUILD.bazel
passes the code needs' path as the option rust_code_needs.
"""

import os

TYPES = [
    ("comp", "Component", "COMP-", "#E3F2FD", "node"),
    ("unit", "Unit", "UNIT-", "#E8EAF6", "component"),
    ("fm", "Failure mode", "FM-", "#FDECEA", "node"),
    ("mit", "Mitigation", "MIT-", "#E6F4EA", "node"),
    ("threat", "Threat", "THR-", "#FFF3E0", "node"),
    ("ctrl", "Control", "CTRL-", "#E0F2F1", "node"),
    ("impl", "Code", "CODE-", "#F5F5F5", "artifact"),
]

FIELDS = {
    "argument": {
        "description": "Failure mode: why the unit's tests fully verify it (low complexity)",
        "nullable": True,
    },
    "category": {"description": "Threat: attack vector category", "nullable": True},
    "not_applicable": {"description": "Threat: why it does not apply", "nullable": True},
    "level": {"description": "Test: unit, multi-unit, component or integration", "nullable": True},
    "path": {"description": "Code or test: the Rust file", "nullable": True},
    "crate": {"description": "Code or test: the crate", "nullable": True},
    "complexity": {"description": "Code: summed cyclomatic complexity", "nullable": True},
    "max_complexity": {"description": "Code: highest cyclomatic complexity of a function", "nullable": True},
    "lines": {"description": "Code: lines of code", "nullable": True},
}

LINKS = {
    "belongs_to": {"incoming": "has unit", "outgoing": "belongs to", "target_types": ["comp"]},
    "mitigates": {"incoming": "mitigated by", "outgoing": "mitigates", "target_types": ["fm", "threat"]},
    "implements": {"incoming": "implemented by", "outgoing": "implements", "target_types": ["unit", "mit", "ctrl"]},
}

# Existing links that reach the new types too.
EXTEND = {
    "satisfies": ["req"],
    "affects": ["comp", "unit"],
    "verifies": ["unit", "comp", "mit", "ctrl"],
}


def _configure(app, config):
    known = {t["directive"] for t in config.needs_types}
    for directive, title, prefix, color, style in TYPES:
        if directive not in known:
            config.needs_types.append(
                {"directive": directive, "title": title, "prefix": prefix, "color": color, "style": style}
            )
    config.needs_fields = {**FIELDS, **config.needs_fields}
    links = dict(config.needs_links)
    for name, extra in EXTEND.items():
        if name in links:
            link = dict(links[name])
            link["target_types"] = sorted(set(link.get("target_types", [])) | set(extra))
            links[name] = link
    links.update({k: v for k, v in LINKS.items() if k not in links})
    config.needs_links = links
    if config.rust_code_needs:
        # needimport resolves a path relative to the importing document; give
        # it relative to the source directory's root (the Repository chapter
        # imports it from repository/).
        path = os.path.abspath(config.rust_code_needs)
        config.needs_import_keys = {
            **config.needs_import_keys,
            "rust_code": os.path.relpath(path, os.path.join(app.srcdir, "repository")),
        }


def setup(app):
    app.add_config_value("rust_code_needs", "", "env")
    # Before sphinx-needs reads its configuration.
    app.connect("config-inited", _configure, priority=100)
    return {"parallel_read_safe": True, "parallel_write_safe": True}
