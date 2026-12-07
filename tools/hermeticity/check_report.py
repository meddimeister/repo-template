"""Fails when a hermeticity report (defs.bzl) lists problems.

  check_report.py <what the report checks> <runfiles path of the report>
"""

import sys

from python.runfiles import Runfiles


def main(argv):
    what, report = argv
    with open(Runfiles.Create().Rlocation(report), encoding="utf-8") as f:
        problems = [line.rstrip("\n") for line in f if line.strip()]
    if problems:
        print(f"{what}: {len(problems)} problem(s)\n")
        print("\n".join(problems))
        return 1
    print(f"{what}: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
