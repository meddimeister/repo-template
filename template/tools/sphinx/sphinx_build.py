"""The hermetic sphinx-build behind the sphinx_docs rule (defs.bzl).

sphinx_build.py --plantuml <launcher> [--plantuml-flag F]... --plantuml-font <file.ttf>
                [--diagram <file.puml> <file.svg>]... --out <path>
                (--dir | --single <ext>) [--needs-json <path>]
                -- <sphinx-build arguments> <source dir>

--diagram     the picture of a diagram file, rendered by an action of its own
              (plantuml_images.py)
--dir         builds into the directory --out
--single ext  the builder writes one .ext file (PDF, needs.json) among
              intermediate files: it builds into a scratch directory and
              copies that file to --out
--needs-json  moves needs.json (sphinx-needs, needs_build_json) out of
              the built directory to this path
"""

import argparse
import contextlib
import gc
import io
import os
import shutil
import sys
import tempfile
from pathlib import Path

from sphinx.cmd.build import main as sphinx_main

from tools.plantuml.fonts import fontconfig_env
from tools.sphinx import plantuml_images

# Set by the Python launcher; the Java launcher behind --plantuml must find
# its own runfiles.
LAUNCHER_VARIABLES = ("RUNFILES_DIR", "RUNFILES_MANIFEST_FILE", "JAVA_RUNFILES")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--plantuml", required=True)
    parser.add_argument("--plantuml-flag", action="append", default=[])
    parser.add_argument("--plantuml-font", required=True)
    parser.add_argument("--diagram", nargs=2, action="append", default=[], metavar=("PUML", "SVG"))
    parser.add_argument("--out", required=True)
    kind = parser.add_mutually_exclusive_group(required=True)
    kind.add_argument("--dir", action="store_true")
    kind.add_argument("--single", metavar="EXT")
    parser.add_argument("--needs-json")
    parser.add_argument("sphinx_args", nargs="+")
    args = parser.parse_args()

    with tempfile.TemporaryDirectory() as work:
        work = Path(work)
        os.environ["HOME"] = str(work / "home")
        (work / "home").mkdir()
        for name in LAUNCHER_VARIABLES:
            os.environ.pop(name, None)
        os.environ.update(fontconfig_env(args.plantuml_font, work))
        # sphinxcontrib-plantuml runs this command (absolute: it changes the
        # working directory).
        plantuml = " ".join([os.path.abspath(args.plantuml), *args.plantuml_flag])
        plantuml_images.use_rendered(args.diagram)
        out_dir = work / "out" if args.single else Path(args.out)
        sphinx_args = [
            *args.sphinx_args[:-1],
            "-D",
            f"plantuml={plantuml}",
            "-d",
            str(work / "doctrees"),
            args.sphinx_args[-1],
            str(out_dir),
        ]

        # The process ends with the build and never holds much garbage: searching
        # millions of document nodes for it again and again only costs time.
        gc.disable()

        # Keep the builder's chatter out of the build log unless it fails.
        log = io.StringIO()
        with contextlib.redirect_stdout(log):
            status = sphinx_main(sphinx_args)
        if status:
            print(log.getvalue())
            return status

        if args.single:
            files = sorted(out_dir.glob("*." + args.single))
            if len(files) != 1:
                print(f"expected one .{args.single} file, got: {[f.name for f in files]}")
                return 1
            shutil.copyfile(files[0], args.out)
        else:
            (out_dir / ".buildinfo").unlink(missing_ok=True)  # contains a non-deterministic hash
        if args.needs_json:
            shutil.move(out_dir / "needs.json", args.needs_json)
    return 0


if __name__ == "__main__":
    sys.exit(main())
