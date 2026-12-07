"""The repository's own Bazel sources as inputs of sandboxed checks.

A lint over every BUILD file cannot be an ordinary target: a package sees
only its own files. This repository rule copies the workspace's BUILD, .bzl,
MODULE, .bazelrc and Python lock files into an external repository, as
@workspace_sources//:<group>. It watches every directory and file it reads,
so Bazel re-runs it (and the checks) exactly when one of them changes.

It skips .git, the bazel-* symlinks, the paths in .bazelignore, nested
workspaces (a directory with its own MODULE.bazel, e.g. a git worktree) and
user.bazelrc (personal, not versioned).

Each file is stored as tree/<path>.txt (a copied BUILD file would otherwise
start a package); checks restore the original names.
"""

_GROUPS = ["starlark", "bazelrc", "python_locks"]

def _group(name):
    if (name in ("BUILD", "BUILD.bazel", "MODULE.bazel", "WORKSPACE", "WORKSPACE.bazel") or
        name.endswith(".bzl") or name.endswith(".MODULE.bazel")):
        return "starlark"
    if (name == ".bazelrc" or name.endswith(".bazelrc")) and name != "user.bazelrc":
        return "bazelrc"
    if name == "requirements_lock.txt":
        return "python_locks"
    return None

def _ignored(rctx, root):
    ignore = root.get_child(".bazelignore")
    if not ignore.exists:
        return []
    lines = rctx.read(ignore, watch = "yes").splitlines()
    return [line.strip().rstrip("/") for line in lines if line.strip() and not line.strip().startswith("#")]

def _workspace_sources_impl(rctx):
    root = rctx.path(Label("@@//:MODULE.bazel")).dirname
    ignored = _ignored(rctx, root)
    files = {group: [] for group in _GROUPS}
    pending = [(root, "")]

    # Starlark has no recursion and no while loop: walk with a bounded loop.
    for _ in range(1000000):
        if not pending:
            break
        directory, prefix = pending.pop()
        for child in directory.readdir(watch = "yes"):
            rel = prefix + child.basename
            if child.is_dir:
                if child.basename == ".git" or rel in ignored or (not prefix and child.basename.startswith("bazel-")):
                    continue
                if child.get_child("MODULE.bazel").exists:
                    continue  # a nested workspace
                pending.append((child, rel + "/"))
                continue
            group = _group(child.basename)
            if group:
                rctx.file("tree/%s.txt" % rel, rctx.read(child, watch = "yes"), executable = False)
                files[group].append("tree/%s.txt" % rel)

    rctx.file("BUILD.bazel", "\n".join([
        "filegroup(name = %r, srcs = %r, visibility = [\"//visibility:public\"])" % (group, sorted(srcs))
        for group, srcs in files.items()
    ]) + "\n")

workspace_sources = repository_rule(
    implementation = _workspace_sources_impl,
    doc = "Copies the workspace's BUILD, .bzl, MODULE, .bazelrc and Python lock files for checks.",
)
