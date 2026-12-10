"""Passes once its inputs are built: for checks that run while building.

clippy and rustdoc fail the build on a finding, so a test that depends on
their outputs fails exactly then. The arguments are manifests of the outputs.
"""

import sys
from pathlib import Path

count = sum(len(Path(m).read_text(encoding="utf-8").split()) for m in sys.argv[1:])
print(f"Built and checked: {count} outputs (clippy runs; API documentation)")
