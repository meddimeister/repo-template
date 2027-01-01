"""Compares outputs with their rebuilt copies (defs.bzl: reproducibility_report).

  compare.py --report <file> --pair <short path> <original> <rebuilt> ...
             [--build-script <short path> <rebuilt> <original>...] ...

--build-script names what a package's build script wrote in the second build,
and in the first one, there once per configuration: it must equal one of them.

Writes one line per output file (in directories: per file) that differs or
exists on one side only; an empty report means every output is reproducible.
"""

import argparse
import filecmp
import os
from pathlib import Path


def _tree(path):
    if path.is_dir():
        return {str(p.relative_to(path)): p for p in sorted(path.rglob("*")) if p.is_file()}
    return {"": path}


def differences(name, original, rebuilt):
    found = []
    left, right = _tree(Path(original)), _tree(Path(rebuilt))
    for rel in sorted(left.keys() | right.keys()):
        shown = os.path.join(name, rel) if rel else name
        if rel not in right:
            found.append(f"{shown}: missing in the rebuild")
        elif rel not in left:
            found.append(f"{shown}: only in the rebuild")
        elif not filecmp.cmp(left[rel], right[rel], shallow=False):
            found.append(f"{shown}: differs between two builds of the same inputs")
    return found


def script_differences(name, rebuilt, originals):
    """The differences between a build script's output and its closest original."""
    found = min((differences(name, original, rebuilt) for original in originals), key=len, default=[])
    return [f"{line} (a build script's output; all that uses the package is built again)" for line in found]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", required=True)
    parser.add_argument("--pair", nargs=3, action="append", default=[], metavar=("NAME", "ORIGINAL", "REBUILT"))
    parser.add_argument("--build-script", nargs="+", action="append", default=[], metavar="NAME REBUILT ORIGINAL")
    args = parser.parse_args()
    found = []
    for name, original, rebuilt in args.pair:
        found += differences(name, original, rebuilt)
    for name, rebuilt, *originals in args.build_script:
        found += script_differences(name, rebuilt, originals)
    Path(args.report).write_text("".join(line + "\n" for line in found), encoding="utf-8")


if __name__ == "__main__":
    main()
