"""A project linter for .greeting files: one sentence, capitalized, ending in ".".

Usage: greeting_lint.py --check FILE... (fails on a finding) or
greeting_lint.py --fix FILE... (fixes the files in place).
"""

import sys


def fixed(text):
    sentence = " ".join(text.split()).rstrip(".")
    return sentence[:1].upper() + sentence[1:] + ".\n"


def main(mode, paths):
    failed = False
    for path in paths:
        with open(path, encoding="utf-8") as f:
            text = f.read()
        if fixed(text) == text:
            continue
        if mode == "--fix":
            with open(path, "w", encoding="utf-8") as f:
                f.write(fixed(text))
        else:
            print(f"{path}: not one capitalized sentence ending in '.'")
            failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2:]))
