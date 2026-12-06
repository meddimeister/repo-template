"""Make sphinx-needs output reproducible and printable.

sphinx-needs renders every need as an HTML-oriented layout table. Two things
need fixing for this repository:

* **Reproducibility (all builders).** Each need is wrapped in a container whose
  id is random (``SNCB-<uuid>``). The id is only used by sphinx-needs' collapse
  script, which needs it to be unique and to start with ``SNCB-``, so it is
  replaced with ``SNCB-<need id>``. sphinx-needs also writes a schema
  validation report with timings into the output; it is removed (the
  violations themselves are build warnings).
* **PDF (typsphinx).** The layout tables declare zero columns, which typsphinx
  renders as nothing. For the Typst builders each need is replaced with a plain
  block: a bold heading line (type, ID, title), its content, then a field list
  with its fields and links in both directions.

Links and fields shown in the PDF are the ones configured in ``conf.py``
(``needs_fields`` and ``needs_links``), plus the status.
"""

from docutils import nodes
from sphinx.util.nodes import make_refnode
from sphinx_needs.data import SphinxNeedsData

_PRINT_BUILDERS = {"typst", "typstpdf"}

# After sphinx-needs has rendered its nodes (its doctree-resolved handlers run
# at the default priority, 500).
_PRIORITY = 600


def _need_ref(app, fromdocname, need, text=None):
    return make_refnode(
        app.builder,
        fromdocname,
        need["docname"],
        need["id"],
        nodes.Text(text or need["id"]),
        need["title"],
    )


def _field(name, body):
    field = nodes.field()
    field += nodes.field_name("", name)
    field += nodes.field_body("", body)
    return field


def _printable_need(app, fromdocname, need, table, needs):
    config = app.config
    block = nodes.container(classes=["need", "need_" + need["type"]])
    block["ids"] = list(table["ids"])

    heading = nodes.paragraph()
    heading += nodes.strong(
        "", "%s %s — %s" % (need["type_name"], need["id"], need["title"])
    )
    block += heading
    for entry in table.findall(nodes.entry):
        if "content" in entry["classes"]:
            block.extend(child.deepcopy() for child in entry.children)

    fields = nodes.field_list()
    if need.get("status"):
        fields += _field("Status", nodes.paragraph("", need["status"]))
    for name in getattr(config, "needs_fields", {}):
        value = need.get(name)
        if value:
            fields += _field(name.capitalize(), nodes.paragraph("", str(value)))
    for name, link in getattr(config, "needs_links", {}).items():
        for key, label in (
            (name, link.get("outgoing", name)),
            (name + "_back", link.get("incoming", name + " incoming")),
        ):
            targets = [needs[i] for i in need.get(key) or [] if i in needs]
            if not targets:
                continue
            para = nodes.paragraph()
            for index, target in enumerate(targets):
                if index:
                    para += nodes.Text(", ")
                para += _need_ref(app, fromdocname, target)
            fields += _field(label.capitalize(), para)
    if len(fields):
        block += fields

    return block


def _process(app, doctree, docname):
    printable = app.builder.name in _PRINT_BUILDERS
    needs = SphinxNeedsData(app.env).get_needs_view() if printable else None
    for container in list(doctree.findall(nodes.container)):
        if "need_container" not in container["classes"]:
            continue
        table = next(iter(container.findall(nodes.table)), None)
        if table is None or not table["ids"]:
            continue
        need_id = table["ids"][0]
        container["ids"] = ["SNCB-" + need_id]
        if printable and need_id in needs:
            container.replace_self(
                _printable_need(app, docname, needs[need_id], table, needs)
            )


def _remove_report(app, exception):
    (app.outdir / "schema_violations.json").unlink(missing_ok=True)


def setup(app):
    app.setup_extension("sphinx_needs")
    app.connect("doctree-resolved", _process, priority=_PRIORITY)
    app.connect("build-finished", _remove_report)
    return {"parallel_read_safe": True, "parallel_write_safe": True}
