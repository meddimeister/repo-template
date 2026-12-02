"""Entry point for the hermetic sphinx-build used by the sphinx_docs rule."""

import sys

from sphinx.cmd.build import main

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
