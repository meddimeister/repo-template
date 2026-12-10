"""Builds targets for another platform than the host's.

platform_files(name, srcs, platform, compilation_mode = "")
    The files of srcs, built for platform (a platform() label, e.g.
    @rules_rust//rust/platform:wasip2 or the project's own linux arm64),
    optionally with another compilation mode ("opt" for releases).
"""

def _platform_transition_impl(settings, attr):
    out = {
        "//command_line_option:compilation_mode": attr.compilation_mode or settings["//command_line_option:compilation_mode"],
        "//command_line_option:platforms": str(attr.platform),
    }
    return out

_platform_transition = transition(
    implementation = _platform_transition_impl,
    inputs = [
        "//command_line_option:compilation_mode",
    ],
    outputs = [
        "//command_line_option:compilation_mode",
        "//command_line_option:platforms",
    ],
)

def _platform_files_impl(ctx):
    return [DefaultInfo(files = depset(ctx.files.srcs))]

platform_files = rule(
    implementation = _platform_files_impl,
    doc = "The files of srcs, built for another platform (and compilation mode).",
    attrs = {
        "compilation_mode": attr.string(
            default = "",
            values = ["", "fastbuild", "dbg", "opt"],
            doc = "The compilation mode to build srcs in; default the current one.",
        ),
        "platform": attr.label(mandatory = True, doc = "The platform to build srcs for."),
        "srcs": attr.label_list(cfg = _platform_transition, allow_files = True, mandatory = True),
    },
)
