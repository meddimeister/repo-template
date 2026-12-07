"""Pinned fonts for PlantUML (defs.bzl: plantuml_diagram, //tools/sphinx).

The JDK measures diagram text through the system's fontconfig library. A
generated fonts.conf that lists only the pinned fonts (MODULE.bazel:
dejavu_fonts) keeps the host's fonts out, so diagrams look the same on every
machine.
"""

from pathlib import Path


def fontconfig_env(font, work):
    """Environment for PlantUML: fontconfig sees only the directory of font."""
    work = Path(work)
    conf = work / "fonts.conf"
    conf.write_text(
        '<?xml version="1.0"?>\n<!DOCTYPE fontconfig SYSTEM "fonts.dtd">\n'
        f"<fontconfig><dir>{Path(font).absolute().parent}</dir>"
        f"<cachedir>{work / 'fontconfig-cache'}</cachedir></fontconfig>\n"
    )
    return {"FONTCONFIG_FILE": str(conf)}
