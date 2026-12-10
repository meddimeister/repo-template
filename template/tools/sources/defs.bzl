"""The repository's own Bazel sources as inputs of sandboxed checks.

A lint over every BUILD file cannot be an ordinary target: a package sees
only its own files. This repository rule copies the workspace's source files
that checks read into an external repository, one filegroup per kind, as
@workspace_sources//:<group> (see _groups below; a file may be in several).
A project declares its own instance with its own groups in
project.MODULE.bazel (//tools/api:repositories.bzl). It watches every directory and file it reads,
so Bazel re-runs it (and the checks) exactly when one of them changes.

It skips .git, the bazel-* symlinks, the paths in .bazelignore, nested
workspaces (a directory with its own MODULE.bazel, e.g. a git worktree) and
user.bazelrc (personal, not versioned) and .copier-answers.yml (written by
copier).

Each file is stored as tree/<path>.txt (a copied BUILD file would otherwise
start a package); checks restore the original names.
"""

_GROUPS = [
    "starlark",
    "bazelrc",
    "python_locks",
    "python",
    "shell",
    "json",
    "yaml",
    "github_actions",
    "markdown",
    "toml",
    "rst",
]

_EXTENSIONS = {
    ".bash": "shell",
    ".json": "json",
    ".md": "markdown",
    ".py": "python",
    ".rst": "rst",
    ".sh": "shell",
    ".toml": "toml",
    ".yaml": "yaml",
    ".yml": "yaml",
}

def _groups(rel, name):
    """The groups of the file at workspace path rel (basename name)."""
    if (name in ("BUILD", "BUILD.bazel", "MODULE.bazel", "WORKSPACE", "WORKSPACE.bazel") or
        name.endswith(".bzl") or name.endswith(".MODULE.bazel")):
        return ["starlark"]
    if name == ".bazelrc" or name.endswith(".bazelrc"):
        return ["bazelrc"]
    if name == "requirements_lock.txt":
        return ["python_locks"]
    if rel.startswith(".githooks/") and "." not in name:
        return ["shell"]  # git hooks are shell scripts without an extension
    dot = name.rfind(".")
    group = _EXTENSIONS.get(name[dot:]) if dot > 0 else None
    if not group:
        return []
    if group == "yaml" and rel.startswith(".github/workflows/"):
        return ["yaml", "github_actions"]
    return [group]

def _custom_groups(groups, name):
    """The groups of a file named name: {group: [".ext" or file name]}."""
    found = []
    for group, patterns in groups.items():
        for pattern in patterns:
            if (pattern.startswith(".") and name.endswith(pattern) and name != pattern) or name == pattern:
                found.append(group)
                break
    return found

def _ignored(rctx, root):
    ignore = root.get_child(".bazelignore")
    if not ignore.exists:
        return []
    lines = rctx.read(ignore, watch = "yes").splitlines()
    return [line.strip().rstrip("/") for line in lines if line.strip() and not line.strip().startswith("#")]

def workspace_files(rctx):
    """Every source file of the workspace, watched: a list of (path, rctx path).

    Skips what the module docstring lists. For repository rules over the
    workspace's files (this one, //tools/rust:repositories.bzl).

    Args:
      rctx: the repository context.

    Returns:
      (workspace-relative path, path) of each file, in walk order.
    """
    root = rctx.path(Label("@@//:MODULE.bazel")).dirname
    ignored = _ignored(rctx, root)
    found = []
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
            if child.basename in ("user.bazelrc", ".copier-answers.yml"):
                continue  # personal, or written by copier
            found.append((rel, child))
    return found

def _workspace_sources_impl(rctx):
    custom = rctx.attr.groups
    files = {group: [] for group in (custom.keys() if custom else _GROUPS)}
    for rel, child in workspace_files(rctx):
        groups = _custom_groups(custom, child.basename) if custom else _groups(rel, child.basename)
        if groups:
            rctx.file("tree/%s.txt" % rel, rctx.read(child, watch = "yes"), executable = False)
            for group in groups:
                files[group].append("tree/%s.txt" % rel)

    rctx.file("BUILD.bazel", "\n".join([
        "filegroup(name = %r, srcs = %r, visibility = [\"//visibility:public\"])" % (group, sorted(srcs))
        for group, srcs in files.items()
    ]) + "\n")

workspace_sources = repository_rule(
    implementation = _workspace_sources_impl,
    doc = "Copies the workspace's source files, by kind, for the lints and hermeticity checks.",
    attrs = {
        "groups": attr.string_list_dict(
            doc = "{group: [\".ext\" or file name]}; empty for the template's own groups (_groups).",
        ),
    },
)
