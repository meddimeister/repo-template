"""Checks over the build graph that keep the build hermetic (bazel test //:hermeticity).

hermeticity_report
    Visits every target the given targets depend on (an aspect) and reports
    each action of this repository's own targets that runs the host shell
    (ctx.actions.run_shell, genrule, also inside third-party macros), and
    each target tagged to leave the sandbox or use the network. Targets of
    other repositories are trusted. (The rules' own code is checked by
    sources_check.py, e.g. for use_default_shell_env: actions of Bazel's
    rulesets get the fixed PATH of --incompatible_strict_action_env.)

reproducibility_report
    Builds the given targets a second time, in a separate configuration with
    its own output directory, and compares the outputs byte for byte. Equal
    outputs prove they do not depend on the time, the output path or random
    values, which is what lets Bazel's cache reuse them.

Both write a report file; check_report.py fails a test when it is not empty.
"""

load("@bazel_skylib//rules:common_settings.bzl", "BuildSettingInfo")

HermeticityInfo = provider(
    doc = "Hermeticity problems found in a target and its dependencies.",
    fields = {"problems": "depset of strings"},
)

# argv[0] of an action created with ctx.actions.run_shell.
_HOST_SHELLS = ["/bin/bash", "/bin/sh", "/usr/bin/bash", "/usr/bin/sh", "bash", "sh"]

# Tags that take an action out of the sandbox or give it network access.
_UNSANDBOXED_TAGS = ["local", "no-sandbox", "requires-network"]  # hermeticity: allow

def _attr_targets(value):
    if type(value) == "Target":
        return [value]
    if type(value) == "list":
        return [v for v in value if type(v) == "Target"]
    if type(value) == "dict":
        return [k for k in value if type(k) == "Target"] + [v for v in value.values() if type(v) == "Target"]
    return []

def _hermeticity_aspect_impl(target, ctx):
    problems = []
    if target.label.repo_name == "":
        for action in target.actions:
            argv = action.argv or []
            if argv and argv[0] in _HOST_SHELLS:
                problems.append("%s: action %s runs the host shell %s (ctx.actions.run_shell); run a Bazel-built tool with ctx.actions.run" % (
                    target.label,
                    action.mnemonic,
                    argv[0],
                ))
        for tag in getattr(ctx.rule.attr, "tags", []):
            if tag in _UNSANDBOXED_TAGS:
                problems.append("%s: tag \"%s\" takes it out of the sandbox or gives it network access" % (target.label, tag))

    transitive = []
    for name in dir(ctx.rule.attr):
        for dep in _attr_targets(getattr(ctx.rule.attr, name)):
            if HermeticityInfo in dep:
                transitive.append(dep[HermeticityInfo].problems)
    return [HermeticityInfo(problems = depset(problems, transitive = transitive))]

hermeticity_aspect = aspect(
    implementation = _hermeticity_aspect_impl,
    attr_aspects = ["*"],
    doc = "Collects the hermeticity problems of a target and everything it depends on.",
)

def _hermeticity_report_impl(ctx):
    problems = depset(transitive = [t[HermeticityInfo].problems for t in ctx.attr.targets]).to_list()
    report = ctx.actions.declare_file(ctx.label.name + ".txt")
    ctx.actions.write(report, "".join([p + "\n" for p in sorted(problems)]))
    return [DefaultInfo(files = depset([report]))]

hermeticity_report = rule(
    implementation = _hermeticity_report_impl,
    doc = "Writes the hermeticity problems of the targets and their dependencies, one per line.",
    attrs = {
        "targets": attr.label_list(aspects = [hermeticity_aspect]),
    },
)

_EXECUTION_INFO = "//command_line_option:modify_execution_info"

# The second build must never take a result of the first from a shared cache
# (--disk_cache; with path mapping their actions are alike): the comparison
# would prove nothing. So its actions do not use one, except the slow kinds
# below. Those carry a mark nothing reads, which makes them other actions than
# the first build's: the cache holds the results of both builds, each from a
# run of its own. _marked_aspect fails the build when one lacks it.
_MARK = "HERMETICITY_BUILD"
_MARKED = ["PlantUML", "SphinxBuild"]

# The settings the transitions of this check read and set. Starlark cannot
# read the other flags when the command line sets them, so their values are
# replaced.
SECOND_BUILD_INPUTS = []
SECOND_BUILD_SETTINGS = [
    "//tools/hermeticity:rebuild",
    _EXECUTION_INFO,
]

def _rebuild_transition_impl(_settings, _attr):
    return {
        "//tools/hermeticity:rebuild": True,
        _EXECUTION_INFO: ["(?!(%s)$).*=+no-cache" % "|".join(_MARKED)],
    }

_rebuild_transition = transition(
    implementation = _rebuild_transition_impl,
    inputs = SECOND_BUILD_INPUTS,
    outputs = SECOND_BUILD_SETTINGS,
)

# For a rule of ours whose action is in _MARKED: this attribute, and the
# action's env = build_mark(ctx).
BUILD_MARK_ATTRS = {
    "_second_build": attr.label(default = Label("//tools/hermeticity:rebuild")),
}

def build_mark(ctx):
    """The variable that marks the second build's actions, for their env."""
    return {_MARK: "second"} if ctx.attr._second_build[BuildSettingInfo].value else {}

def _marked_aspect_impl(target, ctx):
    if ctx.attr._second_build[BuildSettingInfo].value:
        for action in target.actions:
            if action.mnemonic in _MARKED and _MARK not in str(action.env):
                fail("%s: its %s action in the second build lacks %s, so a shared cache could answer it with the first build's result" % (
                    target.label,
                    action.mnemonic,
                    _MARK,
                ))
    return []

_marked_aspect = aspect(
    implementation = _marked_aspect_impl,
    attr_aspects = ["*"],
    attrs = BUILD_MARK_ATTRS,
    doc = "Fails when an action of the second build could be taken for one of the first.",
)

def _files_by_path(targets):
    return {f.short_path: f for t in targets for f in t[DefaultInfo].files.to_list()}

def _reproducibility_report_impl(ctx):
    original = _files_by_path(ctx.attr.targets)
    rebuilt = _files_by_path(ctx.attr.rebuilt)
    report = ctx.actions.declare_file(ctx.label.name + ".txt")
    args = ctx.actions.args()
    args.add("--report", report)
    for path in sorted(original):
        args.add_all("--pair", [path, original[path], rebuilt[path]], expand_directories = False)
    inputs = original.values() + rebuilt.values()
    ctx.actions.run(
        executable = ctx.executable._compare,
        arguments = [args],
        inputs = depset(inputs),
        outputs = [report],
        mnemonic = "CompareRebuild",
        progress_message = "Comparing the rebuilt outputs of %{label}",
    )
    return [DefaultInfo(files = depset([report]))]

_reproducibility_report = rule(
    implementation = _reproducibility_report_impl,
    attrs = {
        "targets": attr.label_list(mandatory = True),
        "rebuilt": attr.label_list(aspects = [_marked_aspect], cfg = _rebuild_transition, mandatory = True),
        "_compare": attr.label(
            default = "//tools/hermeticity:compare",
            executable = True,
            cfg = "exec",
        ),
    },
)

def reproducibility_report(name, targets, **kwargs):
    """Builds targets twice and writes every output file that differs, one per line.

    Args:
      name: the report's name; it writes <name>.txt.
      targets: the targets whose outputs (DefaultInfo files) must be reproducible.
      **kwargs: common attributes (visibility, tags).
    """
    _reproducibility_report(name = name, targets = targets, rebuilt = targets, **kwargs)
