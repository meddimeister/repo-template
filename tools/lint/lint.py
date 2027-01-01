"""One linter over one kind of file, the same way for every kind.

  bazel test //:lint.<type>   (check)
    Restores the files under their workspace paths in a temporary directory
    and runs every --check command there. Fails if one of them fails.
  bazel run //:format.<type>  (fix)
    Runs every --fix command on the restored files and puts the changed ones
    back, then the checks, to show what is left to fix by hand. In the
    workspace itself dprint would find no file of a git worktree, whose
    folder the main checkout ignores.

The settings come from <type>.lint.json, written by linter() (defs.bzl) from
tools/lint/BUILD.bazel. Each command is one string, split like a shell would
split it; no shell runs it. {<tool>} stands for the path of a tool, {files}
for the files, as separate arguments. The files are runfiles paths of
@workspace_sources (//tools/sources).
"""

import json
import os
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

from python.runfiles import Runfiles

from tools.sources import tree


def expand(command, tools, files):
    args = []
    for word in shlex.split(command):
        if word == "{files}":
            args.extend(files)
        else:
            args.append(word.format(**tools))
    return args


def run(commands, tools, files, cwd, env):
    failed = False
    for command in commands:
        args = expand(command, tools, files)
        failed |= subprocess.run(args, cwd=cwd, env=env, check=False).returncode != 0
    return failed


def put_back(paths, directory, workspace):
    """Writes the files that a fix changed in directory to the workspace."""
    for path in paths:
        fixed, own = Path(directory, path), Path(workspace, path)
        if fixed.read_bytes() != own.read_bytes():
            own.write_bytes(fixed.read_bytes())


def main(settings_path, mode):
    """Runs the linter of settings_path (runfiles path of <type>.lint.json) in mode check or fix."""
    runfiles = Runfiles.Create()
    with open(runfiles.Rlocation(settings_path), encoding="utf-8") as f:
        settings = json.load(f)
    name = settings["name"]
    tools = {tool: runfiles.Rlocation(path) for tool, path in settings["tools"].items()}
    if not settings["files"]:
        print(f"No {name} files.")
        return 0

    with tempfile.TemporaryDirectory(dir=os.environ.get("TEST_TMPDIR")) as tmp:
        # Tools find their runfiles; caches stay out of the home directory.
        env = dict(os.environ, **runfiles.EnvVars(), XDG_CACHE_HOME=tmp, DPRINT_CACHE_DIR=tmp)

        directory = os.path.join(tmp, "workspace")
        paths = tree.restore(settings["files"], directory)
        if mode == "fix":
            run(settings["fix"], tools, paths, directory, env)
            put_back(paths, directory, os.environ["BUILD_WORKSPACE_DIRECTORY"])
        # After a fix: the rest cannot be fixed automatically.
        failed = run(settings["check"], tools, paths, directory, env)

    if mode == "fix":
        print(f"{len(paths)} {name} files formatted" + ("; fix the rest by hand." if failed else "."))
        sys.exit(int(failed))
    if failed:
        hint = f"bazel run //:format.{name}, then fix the rest by hand" if settings["fix"] else "by hand"
        print(f"\nFix with: {hint}")
    else:
        print(f"{len(paths)} {name} files checked, no findings.")
    sys.exit(int(failed))
