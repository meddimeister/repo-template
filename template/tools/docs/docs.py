"""Keeps the documentation and the CI definition consistent with the sources.

check (bazel test //:docs.check)
  * README.md and CLAUDE.md contain the generated block of public targets,
    and it matches the root BUILD.bazel and project.bzl;
  * every `bazel build|test|run` command shown in README.md, CLAUDE.md, the
    Repository chapter of the spec, the agent skills and the workflows calls
    a public target (//:<name>) or a wildcard (//...), never a private one;
  * .github/workflows/ci.yml runs only when elected (vars.CI_JOBS) and does
    nothing but check out, set up Bazel and run
    `bazel test //:ci`: everything CI checks is a Bazel target;
  * the project's Starlark files (project.bzl, project.MODULE.bazel, its
    packages) load template code only from //tools/api, the template's
    stable API (a project.bzl written before the API existed, which loads
    public() from //tools/docs or //tools/public, only gets a note).

update (bazel run //:docs)
  Rewrites the generated blocks in README.md and CLAUDE.md.
"""

import argparse
import os
import re
import sys
from pathlib import Path

import yaml

from tools.docs import public_targets
from tools.sources import tree

BUILD_FILES = ("BUILD.bazel", "project.bzl")
CI_WORKFLOW = ".github/workflows/ci.yml"
# Every CI job runs on GitHub only when the owner elects it (repository variable).
ELECTED = "vars.CI_JOBS"
CI_COMMAND = "bazel test //:ci"
# Steps CI may contain besides CI_COMMAND: infrastructure only.
CI_SETUP = ("actions/checkout@", "./.github/actions/setup-bazel")
# Generated blocks each Markdown file must contain.
BLOCKS = {
    "README.md": ["public targets"],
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
    content = {"public targets": public_targets.markdown(read_public(root))}
    return {b: f"{begin(b)}\n\n{c}\n\n{end(b)}" for b, c in content.items()}


def ci_workflow_errors(path, text):
    """ci.yml may only check out, set up Bazel and run `bazel test //:ci`."""
    errors, ran = [], False
    for job_id, job in (yaml.safe_load(text).get("jobs") or {}).items():
        if ELECTED not in str(job.get("if", "")):
            errors.append(
                f"{path}: job {job_id}: runs without being elected; its `if:` must test `{ELECTED}`"
                " so CI runs on GitHub only when the owner elects it"
            )
        for step in job.get("steps") or []:
            uses, run = step.get("uses", ""), (step.get("run") or "").strip()
            if run == CI_COMMAND and not uses:
                ran = True
            elif uses.startswith(CI_SETUP) and not run:
                continue
            else:
                errors.append(
                    f"{path}: job {job_id}: step '{step.get('name', uses or run)}' is not allowed;"
                    f" CI runs only `{CI_COMMAND}` (make the check a Bazel test instead)"
                )
    if not ran:
        errors.append(f"{path}: no step runs `{CI_COMMAND}`")
    return errors


# --- The template's API: project files load template code only from tools/api -

# Template-owned Starlark files (workspace paths); every other one is the project's.
TEMPLATE_STARLARK = (
    "BUILD.bazel",
    "MODULE.bazel",
    "spec/BUILD.bazel",
    "third_party/python_project/BUILD.bazel",
    "third_party/rust_project/BUILD.bazel",
)
TEMPLATE_DIRS = ("tools/", "third_party/python/", "third_party/python_rust/")
TEMPLATE_LOAD = re.compile(r"""\b(load|use_repo_rule|use_extension)\(\s*"(?:@@?)?//tools/([\w/.-]+)[:"]""")
API = "api"
# public() as project.bzl files written before tools/api existed load it: still works.
LEGACY_LOADS = {("load", "docs"), ("load", "public")}


def api_errors(files):
    """Project Starlark files may load template code only from //tools/api."""
    errors, notes = [], []
    for path, text in sorted(files.items()):
        if path in TEMPLATE_STARLARK or path.startswith(TEMPLATE_DIRS):
            continue
        for match in TEMPLATE_LOAD.finditer(text):
            call, package = match.group(1), match.group(2)
            if package == API:
                continue
            line = text.count("\n", 0, match.start()) + 1
            message = f"{path}:{line}: loads //tools/{package}, a template internal"
            if (call, package) in LEGACY_LOADS:
                notes.append(f"{message} (still works; load it from //tools/api:defs.bzl instead)")
            else:
                errors.append(f"{message}; load it from //tools/api (defs.bzl, repositories.bzl)")
    return errors, notes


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
    parser.add_argument("--starlark", nargs="*", default=[], help="runfiles paths of @workspace_sources//:starlark")
    args = parser.parse_args()
    root = Path(os.environ["BUILD_WORKSPACE_DIRECTORY"]) if args.mode == "update" else Path(".")
    blocks = render(root)
    errors = []

    if args.mode == "update":
        for name, wanted in BLOCKS.items():
            path = root / name
            text = path.read_text(encoding="utf-8")
            new = text
            for block in wanted:
                if len(block_re(block).findall(new)) != 1:
                    print(f"{name}: add one block to fill:\n{begin(block)}\n{end(block)}")
                    return 1
                new = block_re(block).sub(lambda _, block=block: blocks[block], new)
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
    errors += ci_workflow_errors(CI_WORKFLOW, (root / CI_WORKFLOW).read_text(encoding="utf-8"))
    api, notes = api_errors({rel: f.read_text(encoding="utf-8") for rel, f in tree.files(args.starlark).items()})
    if notes:
        print("\n".join(notes))
    if errors or api:
        print("\n".join(errors + api))
        if errors:
            print(
                "\nFix: declare called targets with public() (root BUILD.bazel or project.bzl), call them as"
                "\n//:<name>, and run `bazel run //:docs`."
            )
        if api:
            print("\nThe template's API for the project is //tools/api; everything else under tools/ may change.")
        return 1
    print("Public targets, CI, documentation and the project's use of the template API are consistent.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
