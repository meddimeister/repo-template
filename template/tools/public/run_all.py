"""Runs several binaries one after the other: the suite behind //:format.

  run_all.py <runfiles path> ...

Each one runs even if an earlier one failed; the exit code is 1 if any failed.
"""

import os
import subprocess
import sys

from python.runfiles import Runfiles


def main(paths):
    runfiles = Runfiles.Create()
    env = dict(os.environ, **runfiles.EnvVars())
    failed = []
    for path in paths:
        print(f"\n=== {path.split('/', 1)[1]}", flush=True)
        if subprocess.run([runfiles.Rlocation(path)], env=env, check=False).returncode:
            failed.append(path)
    if failed:
        print(f"\n{len(failed)} of {len(paths)} failed; fix the rest by hand.")
    return int(bool(failed))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
