"""The files of @workspace_sources (defs.bzl), by their workspace paths."""

import shutil
from pathlib import Path

from python.runfiles import Runfiles


def files(rlocationpaths):
    """{workspace path: readable path} for the given runfiles paths."""
    runfiles = Runfiles.Create()
    found = {}
    for rlocationpath in rlocationpaths:
        # <repo>/tree/<workspace path>.txt
        rel = rlocationpath.split("/", 1)[1].removeprefix("tree/").removesuffix(".txt")
        found[rel] = Path(runfiles.Rlocation(rlocationpath))
    return found


def restore(rlocationpaths, directory):
    """Copies the files into directory under their workspace paths; returns those paths."""
    directory = Path(directory)
    paths = []
    for rel, source in sorted(files(rlocationpaths).items()):
        target = directory / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        paths.append(rel)
    return paths
