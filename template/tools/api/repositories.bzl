"""The template's API for project.MODULE.bazel: repository rules.

  workspace_sources(name, groups = {})
      Copies the workspace's files of the given kinds into @<name>, one
      filegroup per group: groups = {"proto": [".proto"]} gives
      @<name>//:proto with every .proto file outside .bazelignore. An entry
      starting with "." is an extension, any other a file name. Use it for a
      linter over a file type the template does not cover:

        project_sources = use_repo_rule("//tools/api:repositories.bzl", "workspace_sources")

        project_sources(
            name = "project_sources",
            groups = {"proto": [".proto"]},
        )
"""

load("//tools/sources:defs.bzl", _workspace_sources = "workspace_sources")

workspace_sources = _workspace_sources
