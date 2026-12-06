"""Report the trace between use cases, requirements, decisions and tests.

Reads needs.json (built from the specification by //spec:needs, which already
fails on broken links and on requirements without a use case) and prints the
coverage.

Fails on gaps: use cases that no requirement satisfies. (They fail this test
rather than the spec build, so the spec can still be built and read while a
new use case waits for its requirements.)

Lists, without failing: open ends that are normal while an idea grows, such as
requirements without tests yet and proposed decisions.
"""

import json
import sys

from python.runfiles import Runfiles

TYPES = [("uc", "use cases"), ("req", "requirements"), ("dec", "decisions"), ("test", "tests")]


def load_needs(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return data["versions"][data["current_version"]]["needs"]


def ids(needs):
    return ", ".join(sorted(n["id"] for n in needs)) or "none"


def main(argv):
    needs = load_needs(Runfiles.Create().Rlocation(argv[1]))
    by_type = {t: [n for n in needs.values() if n["type"] == t] for t, _ in TYPES}

    print("Trace: " + ", ".join(f"{len(by_type[t])} {name}" for t, name in TYPES))

    gaps = {
        "Use cases without requirements": [
            n for n in by_type["uc"] if not n.get("satisfies_back")
        ],
    }
    open_ends = {
        "Requirements to be verified by test, without a linked test": [
            n for n in by_type["req"]
            if "test" in (n.get("verification") or "").lower() and not n.get("verifies_back")
        ],
        "Proposed decisions": [
            n for n in by_type["dec"] if n.get("status") == "proposed"
        ],
    }
    failed = False
    for title, items in gaps.items():
        print(f"{'FAIL' if items else 'ok'}    {title}: {len(items)}" + (f" ({ids(items)})" if items else ""))
        failed |= bool(items)
    for title, items in open_ends.items():
        print(f"open  {title}: {len(items)}" + (f" ({ids(items)})" if items else ""))

    if not needs:
        print("No needs found: is sphinx-needs configured in spec/conf.py?")
        return 1
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
