"""Checks the repository's Bazel sources against the hermeticity rules.

  .bazelrc files    no host environment for actions (--action_env, ...), no
                    unsandboxed strategies, no network for actions; .bazelrc
                    itself sets --incompatible_strict_action_env,
                    --sandbox_default_allow_network=false and empties the
                    host folders (--sandbox_tmpfs_path), and results are
                    reused between working copies (--disk_cache)
  BUILD, .bzl       no ctx.actions.run_shell, genrule or sh_* (host shell),
                    no use_default_shell_env, no tags or execution
                    requirements that leave the sandbox or the cache
  MODULE files      every download pinned by a hash, overrides pinned, pip
                    hubs take prebuilt wheels only (download_only = True)
  Python locks      every package pinned with a hash

A line that must break a rule (e.g. one naming the rules) carries the comment
`hermeticity: allow`.

  sources_check.py --starlark <files> --bazelrc <files> --python-locks <files>
(runfiles paths of @workspace_sources, see //tools/sources)
"""

import argparse
import ast
import re
import sys

from tools.sources import tree

ALLOW = "hermeticity: allow"

# --- .bazelrc --------------------------------------------------------------------

# Empty inside the Linux sandbox (.bazelrc), checked by host_test.py too.
HOST_FOLDERS = ("/etc", "/usr/share", "/usr/local", "/opt", "/var", "/root", "/srv", "/mnt", "/media")

REQUIRED_FLAGS = {
    ".bazelrc": [
        "--incompatible_strict_action_env",
        "--sandbox_default_allow_network=false",
        "--enable_platform_specific_config",
        "--disk_cache=~/.cache/bazel/disk-cache",
        "--experimental_output_paths=strip",
        *(f"--sandbox_tmpfs_path={p}" for p in HOST_FOLDERS),
    ],
}

# (pattern on a flag, why it breaks hermeticity)
FORBIDDEN_FLAGS = [
    (r"^--(host_)?action_env\b", "passes the host environment to actions"),
    (r"^--(test_env|repo_env)=[A-Za-z_][A-Za-z0-9_]*$", "passes a host variable through"),
    (
        r"^--noincompatible_strict_action_env$|^--incompatible_strict_action_env=(false|0)$",
        "gives actions the host PATH",
    ),
    (r"^--sandbox_default_allow_network(=(true|1|yes))?$", "gives actions network access"),
    (
        r"^--(spawn_strategy|genrule_strategy|strategy)=(.*=)?(.*,)?(local|standalone)\b",
        "runs actions outside the sandbox",
    ),
    (
        r"^--noincompatible_sandbox_hermetic_tmp$|^--incompatible_sandbox_hermetic_tmp=(false|0)$",
        "shares the host /tmp with actions",
    ),
    (r"^--disk_cache=?$", "turns off the cache all working copies share"),
    (r"^--nocache_test_results$|^--cache_test_results=(no|false|0)$", "runs every test again on every build"),
    (r"^--nouse_action_cache$|^--use_action_cache=(no|false|0)$", "turns off the reuse of results"),
    (r"^--experimental_output_paths=(off|content)$", "builds the same step once per configuration"),
]


def bazelrc_errors(path, text):
    errors = []
    flags = []
    for number, line in enumerate(text.splitlines(), 1):
        if ALLOW in line:
            continue
        code = line.split("#", 1)[0].split()
        if not code or code[0] in ("import", "try-import"):
            continue
        for flag in code[1:]:
            flags.append(flag)
            for pattern, why in FORBIDDEN_FLAGS:
                if re.search(pattern, flag):
                    errors.append(f"{path}:{number}: {flag} {why}")
    for flag in REQUIRED_FLAGS.get(path, []):
        if flag not in flags:
            errors.append(f"{path}: must set {flag}")
    return errors


# --- BUILD and .bzl -------------------------------------------------------------

FORBIDDEN_CODE = [
    (r"\.run_shell\s*\(", "runs the host shell; run a Bazel-built tool with ctx.actions.run"),
    (
        r"(^|[^\w.]|native\.)(genrule|sh_binary|sh_test|sh_library)\s*\(",
        "runs the host shell; use run_binary (bazel_skylib) or a py_binary/py_test",
    ),
    (r"\buse_default_shell_env\s*=\s*True", "gives the action the host environment"),
    (r"[\"'](no-sandbox|requires-network|no-remote-exec)[\"']", "takes actions out of the sandbox"),
    (
        r"[\"'](no-cache|no-remote|no-remote-cache|external)[\"']",
        "runs again although nothing it reads changed; say why in a comment when it must",
    ),
    (r"\btags\s*=\s*\[[^\]]*[\"']local[\"']", "runs actions outside the sandbox"),
    (r"\blocal\s*=\s*(True|1)\b", "runs actions outside the sandbox"),
]


def _code_lines(text):
    """(line number, line without its comment) of lines not marked ALLOW."""
    for number, line in enumerate(text.splitlines(), 1):
        if ALLOW not in line:
            yield number, re.sub(r"#.*$", "", line)


def starlark_errors(path, text):
    errors = []
    for number, line in _code_lines(text):
        for pattern, why in FORBIDDEN_CODE:
            if re.search(pattern, line):
                errors.append(f"{path}:{number}: `{line.strip()}` {why}")
    if path == "MODULE.bazel" or path.endswith(".MODULE.bazel"):
        errors += module_errors(path, text)
    return errors


# --- MODULE files ---------------------------------------------------------------

HASHES = ("sha256", "integrity")


def _name(node):
    return node.id if isinstance(node, ast.Name) else node.attr if isinstance(node, ast.Attribute) else None


def module_errors(path, text):
    try:
        module = ast.parse(text)
    except SyntaxError as e:
        return [f"{path}:{e.lineno}: cannot read: {e.msg}"]
    lines = text.splitlines()

    # Names bound to download rules: x = use_repo_rule("...http.bzl", "http_archive").
    downloads = set()
    for node in ast.walk(module):
        if (
            isinstance(node, ast.Assign)
            and isinstance(node.value, ast.Call)
            and _name(node.value.func) == "use_repo_rule"
            and len(node.value.args) == 2
            and isinstance(node.value.args[1], ast.Constant)
            and str(node.value.args[1].value).startswith("http_")
        ):
            downloads.update(t.id for t in node.targets if isinstance(t, ast.Name))

    errors = []
    for node in ast.walk(module):
        if not isinstance(node, ast.Call) or ALLOW in lines[node.lineno - 1]:
            continue
        name, kwargs = _name(node.func), {kw.arg: kw.value for kw in node.keywords}
        where = f"{path}:{node.lineno}"
        if name in downloads and not any(h in kwargs for h in HASHES):
            errors.append(f"{where}: {name}(...) downloads without sha256 or integrity")
        elif name == "archive_override" and not any(h in kwargs for h in HASHES):
            errors.append(f"{where}: archive_override(...) without integrity")
        elif name == "git_override" and "commit" not in kwargs:
            errors.append(f"{where}: git_override(...) must pin a commit")
        elif isinstance(node.func, ast.Attribute) and node.func.attr == "parse" and _name(node.func.value) == "pip":
            only = kwargs.get("download_only")
            if not (isinstance(only, ast.Constant) and only.value is True):
                errors.append(
                    f"{where}: pip.parse(...) must set download_only = True"
                    " (prebuilt wheels; an sdist builds with unpinned tools)"
                )
    return errors


# --- Python locks ---------------------------------------------------------------


def lock_errors(path, text):
    errors = []
    # Requirements are separated by lines that start a new one (not indented).
    for match in re.finditer(r"^([A-Za-z0-9][^\s\\]*==[^\s\\;]+)(.*?)(?=^\S|\Z)", text, re.M | re.S):
        if "--hash=" not in match.group(2):
            line = text.count("\n", 0, match.start()) + 1
            errors.append(f"{path}:{line}: {match.group(1)} has no --hash")
    for number, line in enumerate(text.splitlines(), 1):
        if re.match(r"^[A-Za-z0-9][^\s=]*\s*($|[<>~!]=?|\\)", line) and not line.startswith(("--", "#")):
            errors.append(f"{path}:{number}: {line.strip()} is not pinned to one version")
    return errors


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--starlark", nargs="*", default=[])
    parser.add_argument("--bazelrc", nargs="*", default=[])
    parser.add_argument("--python-locks", nargs="*", default=[])
    args = parser.parse_args()

    errors = []
    for files, check in (
        (args.bazelrc, bazelrc_errors),
        (args.starlark, starlark_errors),
        (args.python_locks, lock_errors),
    ):
        for path, source in sorted(tree.files(files).items()):
            errors += check(path, source.read_text(encoding="utf-8"))
    if errors:
        print("\n".join(errors))
        print("\nSee ground rules 1 and 5 in CLAUDE.md: builds are hermetic and stay fast.")
        return 1
    print("The Bazel sources follow the hermeticity rules.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
