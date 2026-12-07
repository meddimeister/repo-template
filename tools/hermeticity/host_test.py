"""Fails when a test sees the host's configuration, shared data or locally
installed tools: proof that the Linux sandbox empties those folders
(.bazelrc: --sandbox_tmpfs_path). What lies there (fonts, certificates, an
OpenSSL, Node or git configuration) would make results depend on the machine.
"""

import os
import sys

from tools.hermeticity.sources_check import HOST_FOLDERS


def main():
    if not sys.platform.startswith("linux"):
        print("Not Linux: the host folders are not emptied here.")
        return 0
    seen = {folder: sorted(os.listdir(folder)) for folder in HOST_FOLDERS if os.path.isdir(folder)}
    full = {folder: names for folder, names in seen.items() if names}
    if full:
        for folder, names in full.items():
            print(f"{folder} is not empty in the sandbox: {', '.join(names[:5])}")
        print("\nSet --sandbox_tmpfs_path for it in .bazelrc (common:linux).")
        return 1
    print("The host folders are empty in the sandbox: " + ", ".join(seen))
    return 0


if __name__ == "__main__":
    sys.exit(main())
