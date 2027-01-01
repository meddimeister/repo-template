"""Turns the code models into needs for the specification (needs.json format).

needs.py --out <code_needs.json> <code.json>...

Every unit and program file becomes a need of type impl (CODE-<CRATE>-<MODULE>)
that implements the units its Unit tags name and the mitigations and controls
tagged in it; every
test becomes a need of type test (TEST-<CRATE>-<TEST PATH>) that verifies
what its tags name. The specification imports them (sphinx_rust.py), so its
links are checked like any other and needs.json holds the whole trace.

Needs hold no line numbers or line counts: nearly every edit changes those,
and each change would build the whole specification again.
"""

import json
import re
import sys
from pathlib import Path


def need_id(*parts):
    """An ID from free text: upper case, words joined by '-'."""
    words = re.split(r"[^A-Za-z0-9]+", "-".join(p for p in parts if p))
    return "-".join(w.upper() for w in words if w)


def test_need_id(model, code_file, test):
    if model["kind"] == "component":
        if code_file["role"] == "component_test":
            return need_id("TEST", model["crate"], Path(code_file["path"]).stem, test["name"])
        return need_id("TEST", model["crate"], test["name"])
    return need_id("TEST", model["label"].split(":")[-1], test["name"])


def code_need_id(model, code_file):
    return need_id(
        "CODE", model["crate"], code_file["module"] or ("program" if code_file["role"] == "program" else "root")
    )


def needs_of(model):
    needs = {}
    for code_file in model["files"]:
        if code_file["role"] in ("unit", "program"):
            implements = list(code_file["units"]) + code_file["implements"]
            functions = code_file["functions"]
            rows = "\n".join(
                f"   * - ``{f['name']}``\n     - {f['unit'] or ''}\n     - {f['complexity']}\n"
                f"     - {', '.join(f['implements']) or ''}"
                for f in functions
            )
            content = f"``{code_file['path']}``: {len(functions)} functions."
            if rows:
                content += (
                    "\n\n.. list-table::\n   :header-rows: 1\n\n"
                    "   * - Function\n     - Unit\n     - Complexity\n     - Implements\n" + rows
                )
            nid = code_need_id(model, code_file)
            needs[nid] = {
                "id": nid,
                "type": "impl",
                "title": code_file["path"],
                "content": content,
                "implements": sorted(set(implements)),
                "path": code_file["path"],
                "crate": model["crate"],
                "complexity": str(code_file["complexity"]),
                "max_complexity": str(max([f["complexity"] for f in functions] or [0])),
            }
        for test in code_file["tests"]:
            nid = test_need_id(model, code_file, test)
            needs[nid] = {
                "id": nid,
                "type": "test",
                "title": test["name"],
                "content": f"``{code_file['path']}``: {test['level'] or 'no'} level test.",
                "verifies": sorted(set(test["verifies"])),
                "level": test["level"] or "",
                "path": code_file["path"],
                "crate": model["crate"],
            }
    return needs


def main(argv):
    out, paths = argv[2], argv[3:]  # --out <file> <code.json>...
    needs = {}
    for path in sorted(paths):
        needs.update(needs_of(json.loads(Path(path).read_text(encoding="utf-8"))))
    data = {
        "current_version": "",
        "project": "rust",
        "versions": {"": {"needs": dict(sorted(needs.items())), "needs_amount": len(needs)}},
    }
    with open(out, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, sort_keys=True)
        f.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
