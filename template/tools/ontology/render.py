"""Renders the ontology (spec/ontology.yaml, LinkML) into the specification.

Writes the ontology chapter, whose relations and rules read as sentences in
the style of Object-Role Modeling, and its class diagram (PlantUML):

    render.py update  writes both into the workspace (bazel run //:ontology)
    render.py check   fails if either differs from what the ontology gives

Reading of the schema:

- A class is a concept; an abstract class only lends its slots and rules.
- Each subset is a section of concepts: its title, its description, a table
  of the classes in it. Classes in no subset form the section "Concepts".
- A slot whose range is a class is a relation, read as a sentence
  ("Each process produces one or more artifacts."), with the slot's title as
  the verb. Any other slot is an attribute.
- A class's rules (title, description, rank) are the rules, by rank.
- The annotation ``avoid`` on a class names words not to use for it; the
  annotation ``diagram: dashed`` on a slot draws it dashed and upwards.
- An enum with a title is a section of terms built from the concepts.
- A class_uri from another vocabulary is listed under "Mappings".
"""

import argparse
import difflib
import os
import sys
from pathlib import Path

from linkml_runtime.utils.schemaview import SchemaView
from python.runfiles import runfiles

CHAPTER = "spec/chapters/ontology.rst"
DIAGRAM = "spec/diagrams/ontology.puml"
HEADER = "Generated from spec/ontology.yaml by `bazel run //:ontology`; do not edit."


def plural(word: str) -> str:
    """The plural of a lowercase noun phrase."""
    return word + ("es" if word.endswith("s") else "s")


def quantity(slot) -> str:
    """The number of values a slot holds, in words."""
    if slot.multivalued:
        return "one or more" if slot.required else "zero or more"
    return "exactly one" if slot.required else "at most one"


def multiplicity(slot) -> str:
    """The number of values a slot holds, as UML multiplicity."""
    if slot.multivalued:
        return "1..*" if slot.required else "*"
    return "1" if slot.required else "0..1"


def annotation(element, tag: str) -> str:
    """The value of one of an element's annotations, or ""."""
    annotations = element.annotations or {}
    # A dict when read with its slots, a JsonObj when read on its own.
    found = annotations.get(tag) if isinstance(annotations, dict) else getattr(annotations, tag, None)
    return "" if found is None else str(getattr(found, "value", found))


def table(header, rows, widths):
    """A reStructuredText list-table."""
    lines = [".. list-table::", "   :header-rows: 1", f"   :widths: {' '.join(map(str, widths))}", ""]
    for row in [header, *rows]:
        for i, cell in enumerate(row):
            lines.append(f"   {'*' if i == 0 else ' '} - {cell}".rstrip())
    return lines + [""]


def heading(text: str, underline: str = "-"):
    return [text, underline * len(text), ""]


class Ontology:
    """The schema, read through LinkML's SchemaView."""

    def __init__(self, path: Path):
        self.view = SchemaView(str(path))
        self.schema = self.view.schema
        self.classes = self.view.all_classes(imports=False)
        self.enums = self.view.all_enums(imports=False)
        self.prefix = self.schema.default_prefix

    def title(self, name: str) -> str:
        return self.classes[name].title or name

    def concrete(self):
        return [c for c in self.classes.values() if not c.abstract]

    def slots(self, cls):
        """The class's slots, its own first, as they apply to it."""
        names = list(self.view.class_slots(cls.name))
        own = [n for n in names if n in cls.slots or n in (cls.attributes or {})]
        return [self.view.induced_slot(n, cls.name) for n in own + [n for n in names if n not in own]]

    def relations(self, cls):
        return [s for s in self.slots(cls) if s.range in self.classes]

    def attributes(self, cls):
        return [s for s in self.slots(cls) if s.range not in self.classes]

    def sentence(self, cls, slot) -> str:
        target = self.title(slot.range).lower()
        noun = plural(target) if slot.multivalued else target
        return f"Each {self.title(cls.name).lower()} {slot.title or slot.name} {quantity(slot)} {noun}."

    def sections(self):
        """(title, description, classes) for each section of concepts."""
        concrete = self.concrete()
        found = []
        for subset in self.view.all_subsets(imports=False).values():
            members = [c for c in concrete if subset.name in (c.in_subset or [])]
            if members:
                found.append((subset.title or subset.name, subset.description, members))
        rest = [c for c in concrete if not c.in_subset]
        if rest:
            found.insert(0, ("Concepts", "", rest))
        return found

    def rules(self):
        found = [r for c in self.classes.values() for r in c.rules or []]
        return sorted(found, key=lambda r: r.rank or 0)

    def attribute(self, slot) -> str:
        name = slot.name.replace("_", " ")
        enum = self.enums.get(slot.range)
        return f"{name} ({', '.join(enum.permissible_values)})" if enum else name

    def mappings(self):
        for c in self.concrete():
            if c.class_uri and not c.class_uri.startswith(f"{self.prefix}:"):
                yield c


def chapter(o: Ontology) -> str:
    out = [f".. {HEADER}", "", *heading(o.schema.title or o.schema.name, "=")]
    if o.schema.description:
        out += [o.schema.description.strip(), ""]
    out += [
        ".. uml:: ../diagrams/ontology.puml",
        "   :caption: The concepts and their relations",
        "   :align: center",
        "",
    ]

    ordered = []
    for title, description, members in o.sections():
        ordered += members
        out += heading(title)
        if description:
            out += [description.strip(), ""]
        avoid = any(annotation(c, "avoid") for c in members)
        rows = [
            [f"**{o.title(c.name)}**", c.description or "", *([annotation(c, "avoid")] if avoid else [])]
            for c in members
        ]
        out += table(
            ["Concept", "Meaning", *(["Avoid"] if avoid else [])], rows, [20, 60, 20] if avoid else [25, 75]
        )

    sentences = [o.sentence(c, s) for c in ordered for s in o.relations(c)]
    if sentences:
        out += heading("Relations") + [f"- {s}" for s in sentences] + [""]

    rules = o.rules()
    if rules:
        out += heading("Rules") + [f"#. {' '.join((r.description or r.title).split())}" for r in rules] + [""]

    lines = [
        f"- **{o.title(c.name)}:** {', '.join(o.attribute(s) for s in o.attributes(c))}."
        for c in ordered
        if o.attributes(c)
    ]
    if lines:
        out += heading("Attributes") + lines + [""]

    for enum in o.enums.values():
        if enum.title:
            out += heading(enum.title)
            if enum.description:
                out += [enum.description.strip(), ""]
            rows = [[f"**{name}**", value.description or ""] for name, value in enum.permissible_values.items()]
            out += table(["Term", "Defined as"], rows, [25, 75])

    mapped = list(o.mappings())
    if mapped:
        out += heading("Mappings") + [f"- {o.title(c.name)}: ``{c.class_uri}``" for c in mapped] + [""]
    return "\n".join(out).rstrip("\n") + "\n"


def diagram(o: Ontology) -> str:
    out = ["' " + HEADER, "@startuml ontology", "!include style.iuml", "hide empty members", "hide circle", ""]
    for c in o.concrete():
        out.append(f'class "{o.title(c.name)}" as {c.name} {{')
        out += [f"  {s.name.replace('_', ' ')}" for s in o.attributes(c)]
        out.append("}")
    out.append("")
    for c in o.concrete():
        for s in o.relations(c):
            arrow = ".up.>" if annotation(s, "diagram") == "dashed" else "-->"
            out.append(f'{c.name} {arrow} "{multiplicity(s)}" {s.range} : {s.title or s.name}')
    out.append("@enduml")
    return "\n".join(out) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=["update", "check"])
    parser.add_argument("--schema", required=True, help="rlocation path of spec/ontology.yaml")
    parser.add_argument("--current", nargs="*", default=[], help="rlocation paths of the rendered files as they are")
    args = parser.parse_args()
    files = runfiles.Create()
    o = Ontology(Path(files.Rlocation(args.schema)))
    rendered = {CHAPTER: chapter(o), DIAGRAM: diagram(o)}

    if args.mode == "update":
        root = Path(os.environ["BUILD_WORKSPACE_DIRECTORY"])
        for path, text in rendered.items():
            (root / path).write_text(text)
            print(f"wrote {path}")
        return 0

    current = {p.split("/", 1)[1]: p for p in args.current}  # <repo>/<workspace path>
    failed = False
    for path, text in rendered.items():
        found = Path(files.Rlocation(current[path])).read_text() if path in current else ""
        if found != text:
            failed = True
            print(f"{path} is out of date; run: bazel run //:ontology", file=sys.stderr)
            sys.stderr.writelines(difflib.unified_diff(found.splitlines(True), text.splitlines(True), path, "rendered"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
