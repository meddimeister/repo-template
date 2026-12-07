"""buildifier over every BUILD, .bzl and MODULE file of the repository.

  check (bazel test //:lint.buildifier)
    Fails on a file that is not formatted or has a lint warning.
  fix (bazel run //:format)
    Formats the files in place and fixes what buildifier can fix.

The file list comes from @workspace_sources (//tools/sources). The check runs
on copies of the files, restored under their workspace paths.
"""

import argparse
import os
import subprocess
import sys
import tempfile

from python.runfiles import Runfiles

from tools.sources import tree


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["check", "fix"])
    parser.add_argument("--buildifier", required=True, help="runfiles path of buildifier")
    parser.add_argument("files", nargs="*", help="runfiles paths of @workspace_sources//:starlark")
    args = parser.parse_args()
    buildifier = Runfiles.Create().Rlocation(args.buildifier)

    if args.mode == "fix":
        workspace = os.environ["BUILD_WORKSPACE_DIRECTORY"]
        paths = sorted(tree.files(args.files))
        result = subprocess.run([buildifier, "-mode=fix", "-lint=fix", *paths], cwd=workspace, check=False)
        # What remains cannot be fixed automatically.
        subprocess.run([buildifier, "-mode=check", "-lint=warn", *paths], cwd=workspace, check=False)
        return result.returncode

    with tempfile.TemporaryDirectory(dir=os.environ.get("TEST_TMPDIR")) as workspace:
        paths = tree.restore(args.files, workspace)
        result = subprocess.run([buildifier, "-mode=check", "-lint=warn", *paths], cwd=workspace, check=False)
    if result.returncode:
        print("\nFix with: bazel run //:format (fixes formatting and most warnings)")
    else:
        print(f"{len(paths)} files formatted, no lint warnings.")
    return result.returncode


if __name__ == "__main__":
    sys.exit(main())
