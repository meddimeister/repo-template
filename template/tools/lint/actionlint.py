"""actionlint over the GitHub Actions workflows (bazel test //:lint.actionlint).

shellcheck and pyflakes integration is disabled so the result does not depend
on tools installed on the host.
"""

import subprocess
import sys

from python.runfiles import Runfiles


def main(argv: list[str]) -> int:
    runfiles = Runfiles.Create()
    actionlint = runfiles.Rlocation(argv[0].removeprefix("--actionlint="))
    workflows = [runfiles.Rlocation(p) for p in argv[1:]]
    if not workflows:
        print("No workflows found.")
        return 0
    cmd = [actionlint, "-no-color", "-shellcheck=", "-pyflakes=", *workflows]
    return subprocess.run(cmd, check=False).returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
