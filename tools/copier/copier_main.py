"""Hermetic copier: `bazel run //tools/copier -- <copier args>`.

Runs in the directory `bazel run` was started from, so relative paths and
`copier update` behave as with an installed copier. Needs `git` on the host
(copier clones the template with it).
"""

import os
import sys

from copier.__main__ import CopierApp

if __name__ == "__main__":
    os.chdir(os.environ.get("BUILD_WORKING_DIRECTORY", os.getcwd()))
    sys.argv[0] = "copier"
    sys.exit(CopierApp.run())
