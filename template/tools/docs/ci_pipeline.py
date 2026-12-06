"""The CI pipeline: read from .github/workflows/ci.yml, rendered with the
public targets each job runs.

Every `bazel build|test|run` line in a job's steps is resolved against the
public targets: an explicit public label stands for itself, a wildcard
(`//...`, `//spec/...`, negated with `-`) for the public targets whose private
target it covers. `bazel build` lists public build targets, `bazel test`
public tests. A command that names a private target is an error.
"""

import re
import shlex
from dataclasses import dataclass, field

import yaml

import public_targets as pt

BAZEL = re.compile(r"^\s*bazel\s+(build|test|run)\b(.*)$")


@dataclass
class Command:
    verb: str
    patterns: list
    text: str
    targets: list = field(default_factory=list)


@dataclass
class Step:
    name: str
    commands: list


@dataclass
class Job:
    id: str
    name: str
    needs: list
    steps: list

    @property
    def targets(self):
        seen = []
        for step in self.steps:
            for command in step.commands:
                seen += [t for t in command.targets if t not in seen]
        return seen


def _covers(pattern, target):
    """Does a positive pattern cover the public target?"""
    if pattern == target.label:
        return True
    if pattern.endswith("/..."):
        base = pattern[2:-4].rstrip("/")
        package = target.actual_package
        return base == "" or package == base or package.startswith(base + "/")
    return pt.canonical(pattern) == pt.canonical(target.actual)


def resolve(verb, patterns, public, where):
    """Public targets a command covers; errors for private labels."""
    errors = []
    positive = [p for p in patterns if not p.startswith("-")]
    negative = [p[1:] for p in patterns if p.startswith("-")]
    for p in positive + negative:
        if not (p.startswith("//:") or p.endswith("/...")):
            errors.append(f"{where}: `bazel {verb}` calls {p}, a private target; call a public one (//:<name>) or a wildcard")
        elif p.startswith("//:") and p not in [t.label for t in public]:
            errors.append(f"{where}: `bazel {verb}` calls {p}, which is not declared with public()")
    kinds = {"build": ("build",), "test": ("test",), "run": ("run",)}[verb]
    covered = [t for t in public
               if t.command in kinds
               and any(_covers(p, t) for p in positive)
               and not any(_covers(p, t) for p in negative)]
    return covered, errors


def parse(workflow_text, public, path="ci.yml"):
    data = yaml.safe_load(workflow_text)
    jobs, errors = [], []
    for job_id, job in data["jobs"].items():
        steps = []
        for step in job.get("steps", []):
            name = step.get("name") or step.get("uses") or "step"
            commands = []
            for line in (step.get("run") or "").splitlines():
                m = BAZEL.match(line)
                if not m:
                    continue
                verb = m.group(1)
                tokens = [t for t in shlex.split(m.group(2)) if t != "--"]
                patterns = [t for t in tokens if t.lstrip("-").startswith("//")]
                targets, errs = resolve(verb, patterns, public, f"{path}: job {job_id}")
                errors += errs
                commands.append(Command(verb, patterns, line.strip(), targets))
            steps.append(Step(name, commands))
        needs = job.get("needs", [])
        jobs.append(Job(job_id, job.get("name", job_id), [needs] if isinstance(needs, str) else needs, steps))
    return jobs, errors


def _levels(jobs):
    depth = {}
    def d(job):
        if job.id not in depth:
            by_id = {j.id: j for j in jobs}
            depth[job.id] = 1 + max((d(by_id[n]) for n in job.needs), default=-1)
        return depth[job.id]
    for job in jobs:
        d(job)
    return [[j for j in jobs if depth[j.id] == level] for level in range(max(depth.values()) + 1)]


def _targets_text(targets):
    return ", ".join(t.label for t in targets) or "none"


def markdown(jobs):
    rows = ["| Job | Runs after | Steps | Public targets |", "| --- | --- | --- | --- |"]
    for job in jobs:
        steps = "<br>".join(
            step.name + "".join(f": `{c.text}`" for c in step.commands) for step in job.steps)
        targets = ", ".join(f"`{t.label}`" for t in job.targets) or "none"
        rows.append(f"| **{job.name}** (`{job.id}`) | {', '.join(job.needs) or '-'} | {steps} | {targets} |")
    return "\n".join(rows)


def rst(jobs):
    lines = [".. list-table::", "   :header-rows: 1", "   :widths: 20 12 43 25", "",
             "   * - Job", "     - Runs after", "     - Steps", "     - Public targets"]
    for job in jobs:
        lines += [f"   * - **{job.name}** (``{job.id}``)", f"     - {', '.join(job.needs) or '-'}"]
        steps = [step.name + "".join(f": ``{c.text}``" for c in step.commands) for step in job.steps]
        if steps:
            lines.append("     - | " + steps[0])
            lines += ["       | " + s for s in steps[1:]]
        else:
            lines.append("     - -")
        lines.append("     - " + (", ".join(f"``{t.label}``" for t in job.targets) or "none"))
    return "\n".join(lines)


def _puml_text(text):
    return text.replace("//", "~//").replace(";", ",")


def plantuml(jobs, style_include=None):
    out = ["@startuml"] + ([f"!include {style_include}"] if style_include else []) + ["start"]

    def job_block(job, indent):
        pad = "  " * indent
        out.append(f'{pad}partition "{job.name}" {{')
        for step in job.steps:
            text = step.name
            for c in step.commands:
                text += "\\n" + c.text
                if c.targets:
                    text += "\\n→ " + _targets_text(c.targets)
            out.append(f"{pad}  :{_puml_text(text)};")
        out.append(f"{pad}}}")

    for level in _levels(jobs):
        if len(level) == 1:
            job_block(level[0], 0)
        else:
            for i, job in enumerate(level):
                out.append("fork" if i == 0 else "fork again")
                job_block(job, 1)
            out.append("end fork")
    out += ["stop", "@enduml"]
    return "\n".join(out)
