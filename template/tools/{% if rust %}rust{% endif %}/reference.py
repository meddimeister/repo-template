"""Documents every Rust component into one linked API reference.

reference.py --out <directory> <command.json>...

Each command is the rustdoc command of one component (reference.bzl). They
run one after the other into the same directory, a component after those it
uses: rustdoc then links the items of other components and keeps one search
over all of them, as `cargo doc` does. rustdoc's own list of crates is not
stable yet, so the first page is written here.
"""

import argparse
import html
import json
import os
import subprocess
import sys
from pathlib import Path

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


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("commands", nargs="*", type=Path)
    options = parser.parse_args()
    commands = {}
    for path in options.commands:
        command = json.loads(path.read_text(encoding="utf-8"))
        commands[value(command["argv"], "--crate-name")] = command
    options.out.mkdir(parents=True, exist_ok=True)
    for name, command in in_order(commands).items():
        argv = [f"--out-dir={options.out}" if a.startswith("--out-dir=") else a for a in command["argv"]]
        done = subprocess.run(argv, env={**os.environ, **command["env"]}, check=False)
        if done.returncode:
            sys.exit(f"rustdoc failed for {name}")
    items = "\n".join(
        f'<li><a href="{html.escape(name)}/index.html">{html.escape(name)}</a></li>' for name in sorted(commands)
    )
    (options.out / "index.html").write_text(PAGE.format(items=items), encoding="utf-8")


if __name__ == "__main__":
    main()
