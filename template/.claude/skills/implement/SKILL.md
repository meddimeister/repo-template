---
name: implement
description: "Implement a piece of work based on an issue, plan or the spec."
disable-model-invocation: true
---

Implement the work described by the user: a GitHub issue, a plan, or requirements in the spec.

If the user passes an issue reference, fetch it with `gh issue view` (and the requirements it names) and state its title before starting. If the reference is ambiguous, ask.

Call the Skill tool with "tdd" where possible, at pre-agreed seams.

Build and run the affected test targets regularly, and `bazel build //...` and `bazel test //...` once at the end. Keep `bazel test //:traceability` green: tests that verify a requirement get their `.. test::` need (see [CONVENTIONS.md](../CONVENTIONS.md)).

When a change touches a template-owned file, stop and follow ground rule 2 in `CLAUDE.md` (propose it for the template) instead of editing it here.

Once done, commit your work to the current branch.

Then call the Skill tool with "review" to review the work. Commit any fixes on top.
