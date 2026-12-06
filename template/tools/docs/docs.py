"""Keeps the generated parts of the documentation current.

  check (bazel test //:docs.check)
    * README.md (public targets, CI pipeline) and CLAUDE.md (public targets)
      contain their generated blocks, and the blocks
      match the root BUILD.bazel, project.bzl, .github/workflows/ci.yml and,
      if the project has one, .github/workflows/project.yml;
    * every `bazel build|test|run` command shown in README.md, CLAUDE.md, the
      Repository chapter of the spec, the agent skills and the workflows calls
      a public target
      (//:<name>) or a wildcard (//..., -//spec/...), never a private one.

  update (bazel run //:docs)
    Rewrites the generated blocks in README.md and CLAUDE.md.
"""

import argparse
import os
import re
import sys
from pathlib import Path

import ci_pipeline
import public_targets

BUILD_FILES = ("BUILD.bazel", "project.bzl")
CI_WORKFLOW = ".github/workflows/ci.yml"
PROJECT_WORKFLOW = ".github/workflows/project.yml"  # optional, project-owned
# Generated blocks each Markdown file must contain.
BLOCKS = {
    "README.md": ["public targets", "CI pipeline"],
    "CLAUDE.md": ["public targets"],
}
COMMAND = re.compile(r"\bbazel\s+(build|test|run)\b((?:\s+(?:--|-?//[^\s`'\")]*))+)")


def begin(block):
    return f"<!-- begin generated: {block} (bazel run //:docs; do not edit) -->"


def end(block):
    return f"<!-- end generated: {block} -->"


def block_re(block):
    return re.compile(re.escape(begin(block)) + r".*?" + re.escape(end(block)), re.S)


def read_public(root):
    return public_targets.parse(*((root / f).read_text(encoding="utf-8") for f in BUILD_FILES))


def render(root):
    public = read_public(root)
    jobs, errors = ci_pipeline.parse((root / CI_WORKFLOW).read_text(encoding="utf-8"), public, CI_WORKFLOW)
    pipeline = ci_pipeline.markdown(jobs)
    if (root / PROJECT_WORKFLOW).exists():
        project_jobs, project_errors = ci_pipeline.parse(
            (root / PROJECT_WORKFLOW).read_text(encoding="utf-8"), public, PROJECT_WORKFLOW)
        errors += project_errors
        pipeline += f"\n\nProject workflow (`{PROJECT_WORKFLOW}`):\n\n" + ci_pipeline.markdown(project_jobs)
    content = {
        "public targets": public_targets.markdown(public),
        "CI pipeline": pipeline,
    }
    return {b: f"{begin(b)}\n{c}\n{end(b)}" for b, c in content.items()}, errors


def _label_ok(label):
    label = re.sub(r"[,;:]+$", "", label.lstrip("-"))
    if label.endswith(".") and not label.endswith("..."):
        label = label[:-1]  # sentence punctuation
    return label.startswith("//:") or label.endswith("/...")


def command_errors(path, text):
    errors = []
    for match in COMMAND.finditer(text):
        for label in match.group(2).split():
            if label != "--" and not _label_ok(label):
                line = text.count("\n", 0, match.start()) + 1
                errors.append(f"{path}:{line}: `{match.group(0).strip()}` calls {label}, a private target")
    return errors


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["check", "update"])
    parser.add_argument("--docs", nargs="*", default=[], help="further files whose commands are checked")
    args = parser.parse_args()
    root = Path(os.environ["BUILD_WORKSPACE_DIRECTORY"]) if args.mode == "update" else Path(".")
    blocks, errors = render(root)

    if args.mode == "update":
        if errors:
            print("\n".join(errors))
            return 1
        for name, wanted in BLOCKS.items():
            path = root / name
            text = path.read_text(encoding="utf-8")
            new = text
            for block in wanted:
                if len(block_re(block).findall(new)) != 1:
                    print(f"{name}: add one block to fill:\n{begin(block)}\n{end(block)}")
                    return 1
                new = block_re(block).sub(lambda _: blocks[block], new)
            if new != text:
                path.write_text(new, encoding="utf-8")
                print(f"updated {name}")
            else:
                print(f"{name} is up to date")
        return 0

    for name, wanted in BLOCKS.items():
        text = (root / name).read_text(encoding="utf-8")
        for block in wanted:
            found = block_re(block).findall(text)
            if len(found) != 1:
                errors.append(f"{name}: expected one generated block '{block}', found {len(found)}")
            elif found[0] != blocks[block]:
                errors.append(f"{name}: the generated block '{block}' is out of date")
            text = block_re(block).sub("", text)
        errors += command_errors(name, text)
    for name in args.docs:
        errors += command_errors(name, (root / name).read_text(encoding="utf-8"))
    if errors:
        print("\n".join(errors))
        print("\nFix: declare called targets with public() (root BUILD.bazel or project.bzl), call them as"
              "\n//:<name>, and run `bazel run //:docs`.")
        return 1
    print("Public targets, CI pipeline and documentation are consistent.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
