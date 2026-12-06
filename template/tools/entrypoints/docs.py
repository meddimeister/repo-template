"""Keeps the documentation consistent with the public entry points.

  check (bazel test //:entry_points.test)
    * README.md and CLAUDE.md each contain the generated entry point block,
      and it matches the root BUILD.bazel;
    * every `bazel build|test|run` command shown in README.md, CLAUDE.md and
      the Repository chapter of the spec calls an entry point (//:<name>) or
      a wildcard pattern (//..., -//spec/...), never a plumbing target.

  update (bazel run //:entry_points.update)
    Rewrites the generated block in README.md and CLAUDE.md.
"""

import argparse
import os
import re
import sys
from pathlib import Path

import entry_points

MARKDOWN = ["README.md", "CLAUDE.md"]
COMMAND = re.compile(r"\bbazel\s+(?:build|test|run)\b((?:\s+(?:--|-?//[^\s`'\")]*))+)")
BLOCK = re.compile(re.escape(entry_points.BEGIN.split(" (")[0]) + r".*?" + re.escape(entry_points.END), re.S)


def allowed(label):
    label = re.sub(r"[,;:]+$", "", label.lstrip("-"))
    if label.endswith(".") and not label.endswith("..."):
        label = label[:-1]  # sentence punctuation
    return label.startswith("//:") or label == "//..." or label.endswith("/...")


def command_errors(path, text):
    errors = []
    for match in COMMAND.finditer(text):
        for label in match.group(1).split():
            if label != "--" and not allowed(label):
                line = text.count("\n", 0, match.start()) + 1
                errors.append(f"{path}:{line}: `{match.group(0).strip()}` calls {label}, not an entry point (//:<name>)")
    return errors


def block_error(path, text, block):
    found = BLOCK.findall(text)
    if len(found) != 1:
        return f"{path}: expected one entry point block ({entry_points.END} marks its end), found {len(found)}"
    if found[0] != block:
        return f"{path}: the entry point block is out of date"
    return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["check", "update"])
    parser.add_argument("--root", help="repository root (default: runfiles, or the workspace for update)")
    parser.add_argument("--build-file", required=True)
    parser.add_argument("--docs", nargs="*", default=[], help="further files whose commands are checked")
    args = parser.parse_args()

    if args.mode == "update":
        root = Path(os.environ["BUILD_WORKSPACE_DIRECTORY"])
    else:
        root = Path(args.root or ".")
    block = entry_points.markdown_block(entry_points.parse((root / args.build_file).read_text(encoding="utf-8")))

    if args.mode == "update":
        for name in MARKDOWN:
            path = root / name
            text = path.read_text(encoding="utf-8")
            if len(BLOCK.findall(text)) != 1:
                print(f"{name}: add one block to fill:\n{entry_points.BEGIN}\n{entry_points.END}")
                return 1
            new = BLOCK.sub(lambda _: block, text)
            if new != text:
                path.write_text(new, encoding="utf-8")
                print(f"updated {name}")
            else:
                print(f"{name} is up to date")
        return 0

    errors = []
    for name in MARKDOWN:
        text = (root / name).read_text(encoding="utf-8")
        if error := block_error(name, text, block):
            errors.append(error)
        errors += command_errors(name, BLOCK.sub("", text))
    for name in args.docs:
        errors += command_errors(name, (root / name).read_text(encoding="utf-8"))
    if errors:
        print("\n".join(errors))
        print("\nFix: declare public targets with entry_point() in BUILD.bazel, call them as //:<name>,"
              "\nand run `bazel run //:entry_points.update`.")
        return 1
    print("Entry points and documentation are consistent.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
