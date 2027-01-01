"""Documents every Rust component into one linked API reference.

reference.py crate --command <command.json> --out <directory> --meta <directory> --component <crate>...
reference.py index --rustdoc <rustdoc> --out <directory> (--part <command.json> <pages> <meta>)...

"crate" runs the rustdoc command of one component (reference.bzl) and writes
its pages, and apart from them what it adds to the files all pages share (the
search, the implementors of its traits). "index" copies the pages of every
component together and lets rustdoc write the shared files, so the components
link to each other and have one search over all of them, as `cargo doc` gives.
rustdoc's own list of crates is not stable yet, so the first page is written
here.

Writing and reading the shared files apart is an unstable option of rustdoc
(rust-lang/rust#130676). The toolchain is pinned and nothing but the
reference is made with it, so RUSTC_BOOTSTRAP allows it here.
"""

import argparse
import html
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

UNSTABLE = {"RUSTC_BOOTSTRAP": "1"}

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>API reference</title>
<style>
:root {{ color-scheme: light dark; }}
body {{ font: 1rem/1.5 system-ui, sans-serif; max-width: 48rem; margin: 2rem auto; padding: 0 1rem; }}
li {{ margin: .5rem 0; }}
</style>
</head>
<body>
<h1>API reference</h1>
<p>Every Rust component. The search on each page covers all of them.</p>
<ul>
{items}
</ul>
</body>
</html>
"""


def value(argv, flag):
    """The value of `--flag=value` in a command."""
    return next(a.split("=", 1)[1] for a in argv if a.startswith(flag + "="))


def uses(argv):
    """The names of the crates a command's crate is given."""
    flags = [a.split("=", 2)[1] for a in argv if a.startswith("--extern=") and a.count("=") == 2]
    return {name.rsplit(":", 1)[-1] for name in flags}


def in_order(commands):
    """The commands by crate name, each after those of the crates it uses."""
    ordered = {}

    def add(name):
        if name in ordered or name not in commands:
            return
        for used in sorted(uses(commands[name]["argv"]) - {name}):
            add(used)
        ordered[name] = commands[name]

    for name in sorted(commands):
        add(name)
    return ordered


def document(options):
    """One component's pages and its part of the shared files."""
    command = json.loads(options.command.read_text(encoding="utf-8"))
    argv = [f"--out-dir={options.out}" if a.startswith("--out-dir=") else a for a in command["argv"]]
    argv += ["-Zunstable-options", f"--write-doc-meta-dir={options.meta}"]
    # rustdoc links to a crate whose folder lies beside the one it writes.
    folders = [options.out / name for name in options.component]
    for folder in folders:
        folder.mkdir(parents=True, exist_ok=True)
    done = subprocess.run(argv, env={**os.environ, **command["env"], **UNSTABLE}, check=False)
    if done.returncode:
        sys.exit("rustdoc failed")
    for folder in folders:
        if not any(folder.iterdir()):
            folder.rmdir()


def copy(source, target):
    """Adds the files of a directory to another, without their permissions: Bazel's are read-only."""
    for folder, _, files in os.walk(source):
        into = target / os.path.relpath(folder, source)
        into.mkdir(parents=True, exist_ok=True)
        for name in files:
            shutil.copyfile(os.path.join(folder, name), into / name)


def index(options):
    """All pages in one directory, with the files they share and the first page."""
    parts = {}
    for command, pages, meta in options.part:
        argv = json.loads(Path(command).read_text(encoding="utf-8"))["argv"]
        parts[value(argv, "--crate-name")] = {"argv": argv, "pages": pages, "meta": meta}
    for part in parts.values():
        copy(part["pages"], options.out)
    argv = [options.rustdoc, "-Zunstable-options", f"--out-dir={options.out}"]
    # The search loses items when rustdoc reads a component before one it uses.
    argv += [f"--read-doc-meta-dir={part['meta']}" for part in in_order(parts).values()]
    done = subprocess.run(argv, env={**os.environ, **UNSTABLE}, check=False)
    if done.returncode:
        sys.exit("rustdoc failed to write the shared files")
    items = "\n".join(
        f'<li><a href="{html.escape(name)}/index.html">{html.escape(name)}</a></li>' for name in sorted(parts)
    )
    (options.out / "index.html").write_text(PAGE.format(items=items), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    steps = parser.add_subparsers(required=True)
    crate = steps.add_parser("crate")
    crate.add_argument("--command", required=True, type=Path)
    crate.add_argument("--out", required=True, type=Path)
    crate.add_argument("--meta", required=True, type=Path)
    crate.add_argument("--component", action="append", default=[])
    crate.set_defaults(run=document)
    together = steps.add_parser("index")
    together.add_argument("--rustdoc", required=True)
    together.add_argument("--out", required=True, type=Path)
    together.add_argument("--part", nargs=3, action="append", default=[], metavar=("COMMAND", "PAGES", "META"))
    together.set_defaults(run=index)
    options = parser.parse_args()
    options.run(options)


if __name__ == "__main__":
    main()
