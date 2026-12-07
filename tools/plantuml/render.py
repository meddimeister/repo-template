"""Renders one PlantUML diagram to one file (defs.bzl: plantuml_diagram).

  render.py --plantuml <launcher> --font <file.ttf> --src <file.puml> --out <file> -- <plantuml flags>

PlantUML names its output after the diagram and writes it next to the
source, so it renders into a scratch directory (keeping !include paths
relative to the diagram) and the one file it writes is moved to --out.
"""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from tools.plantuml.fonts import fontconfig_env

# Set by the Python launcher; the Java launcher must find its own runfiles.
LAUNCHER_VARIABLES = ("RUNFILES_DIR", "RUNFILES_MANIFEST_FILE", "JAVA_RUNFILES")


def plantuml_env(home, font):
    env = {k: v for k, v in os.environ.items() if k not in LAUNCHER_VARIABLES}
    env["HOME"] = str(home)
    env.update(fontconfig_env(font, home))
    return env


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--plantuml", required=True)
    parser.add_argument("--font", required=True)
    parser.add_argument("--src", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("flags", nargs="*")
    args = parser.parse_args()

    with tempfile.TemporaryDirectory() as work:
        out_dir = Path(work, "out")
        cmd = [os.path.abspath(args.plantuml), *args.flags, "-o", str(out_dir), args.src]
        result = subprocess.run(cmd, env=plantuml_env(work, args.font), check=False)
        if result.returncode:
            return result.returncode
        rendered = list(out_dir.iterdir()) if out_dir.exists() else []
        if len(rendered) != 1:
            print(f"{args.src}: expected one diagram, PlantUML wrote {[p.name for p in rendered]}")
            return 1
        shutil.move(rendered[0], args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
