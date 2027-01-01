"""The checks of the Rust quality process, over the specification and the code.

check.py <check> --needs <needs.json> --config <project.rust.toml>
         --code-manifest <file> [--coverage-manifest <file>] [--clippy-manifest <file>]

<check> is one of:

  trace       components, units and tests trace to the specification and
              back (REQ-RUST-DESIGN-ITEMS, -UNIT-IN-CODE, -TEST-LEVELS, -TEST-TRACE)
  complexity  functions and units stay within their limits (REQ-RUST-COMPLEXITY)
  safety      every component and unit has a closed failure-mode analysis
              (REQ-RUST-SAFETY-ANALYSIS)
  security    every component covers every attack vector category with
              closed threats (REQ-RUST-SECURITY-ANALYSIS)
  coverage    every test level reaches its coverage threshold (REQ-RUST-COVERAGE)
  clippy      clippy and the compiler lints find nothing (REQ-RUST-STATIC-ANALYSIS)

Each finding belongs to a component (or integration test), whose quality
level applies: in production it fails the check, in development it is only
reported. Findings that belong to no component (the project's limits, a
requirement) always fail. The limits are the template's defaults, made
stricter by project.rust.toml.
"""

import argparse
import json
import re
import sys
import tomllib
from pathlib import Path

CATEGORIES = [
    "spoofing",
    "tampering",
    "repudiation",
    "information-disclosure",
    "denial-of-service",
    "elevation-of-privilege",
    "malicious-input",
    "supply-chain",
]

DEFAULTS = {
    "complexity": {"function": 10, "unit": 50, "unit_lines": 400, "low": 5},
    # Per level: lowest branch and function coverage. interface: lowest share
    # of the functions a component offers other crates that its component
    # tests or the integration tests call.
    "coverage": {"unit": 100, "multi-unit": 0, "component": 0, "integration": 0, "interface": 100},
}

LEVELS = ["unit", "multi-unit", "component", "integration"]

# One clippy finding in short format: <file>:<line>:<column>: <level>: <message>
ANSI_COLOR = re.compile(r"\x1b\[[0-9;]*m")
CLIPPY_LINE = re.compile(r"^(\S+?):(\d+):\d+: (warning|error)(?:\[\S+\])?: (.*)$")


class Findings:
    """Findings, each with its owner: a component's design ID, an integration
    test's label, or None (always enforced)."""

    def __init__(self):
        self.items = []

    def add(self, owner, message):
        self.items.append((owner, message))

    def extend(self, owner, messages):
        for message in messages:
            self.add(owner, message)


def load_config(path, findings):
    """The limits: the defaults, made stricter (never looser) by the project."""
    data = tomllib.loads(Path(path).read_text(encoding="utf-8")) if path else {}
    config = {section: dict(values) for section, values in DEFAULTS.items()}
    for key, value in data.get("complexity", {}).items():
        if key not in config["complexity"]:
            findings.add(None, f"project.rust.toml: unknown complexity limit {key}")
        elif value > DEFAULTS["complexity"][key]:
            default = DEFAULTS["complexity"][key]
            findings.add(None, f"project.rust.toml: complexity {key} = {value} is looser than the template's {default}")
        else:
            config["complexity"][key] = value
    for key, value in data.get("coverage", {}).items():
        if key not in config["coverage"]:
            findings.add(None, f"project.rust.toml: unknown coverage limit {key}")
        elif value < DEFAULTS["coverage"][key]:
            default = DEFAULTS["coverage"][key]
            findings.add(None, f"project.rust.toml: coverage {key} = {value} is looser than the template's {default}")
        else:
            config["coverage"][key] = value
    config["categories"] = CATEGORIES + list(data.get("security", {}).get("extra_categories", []))
    return config


def read_manifest(path):
    """The files a manifest lists (quality.bzl), as paths in the runfiles."""
    return Path(path).read_text(encoding="utf-8").split()


def load_needs(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return data["versions"][data["current_version"]]["needs"]


class Context:
    """Everything a check reads, with lookups."""

    def __init__(self, args, findings):
        self.config = load_config(args.config, findings)
        self.needs = load_needs(args.needs)
        self.models = [json.loads(Path(p).read_text(encoding="utf-8")) for p in args.code]
        self.coverage = [json.loads(Path(p).read_text(encoding="utf-8")) for p in args.coverage]
        self.components = [m for m in self.models if m["kind"] == "component"]
        self.clippy = list(getattr(args, "clippy", []))
        self.levels = {owner_key(m): m["level"] for m in self.models}

    def enforced(self, owner):
        """True when findings of owner fail: production, test support, or no component."""
        return owner is None or self.levels.get(owner, "production") in ("production", TEST_SUPPORT)

    def kept(self, check, findings):
        """The findings of check that apply: a crate only tests use (test
        support) is test code, which needs no units, tests, coverage or
        analysis, and may do what tests may."""
        return [
            (owner, message)
            for owner, message in findings.items
            if self.levels.get(owner) != TEST_SUPPORT
            or (check not in TEST_SUPPORT_SKIPS and not (check == "clippy" and TEST_CODE.search(message)))
        ]

    def owner_of(self, nid, seen=()):
        """The component a need belongs to (design ID), or None."""
        need = self.needs.get(nid)
        if need is None or nid in seen:
            return None
        if need["type"] == "comp":
            return nid
        link = {"unit": "belongs_to", "fm": "affects", "threat": "affects", "mit": "mitigates", "ctrl": "mitigates"}
        for target in need.get(link.get(need["type"], ""), []):
            owner = self.owner_of(target, (*seen, nid))
            if owner is not None:
                return owner
        return None

    def owner_of_target(self, target):
        """The owner of a coverage target: a unit's component, or the model holding a program file."""
        if target in self.needs:
            return self.owner_of(target)
        for model in self.components:
            if any(f["path"] == target for f in model["files"]):
                return owner_key(model)
        return None

    def of_type(self, kind):
        return [n for n in self.needs.values() if n["type"] == kind]

    def type_of(self, nid):
        return self.needs.get(nid, {}).get("type")

    def back(self, need, link):
        return [self.needs[i] for i in need.get(link + "_back", []) if i in self.needs]

    def units(self, model):
        return [f for f in model["files"] if f["role"] == "unit"]

    def unit_measures(self):
        """{unit: {owner, files, lines, complexity, functions}} over all components' unit files."""
        result = {}
        for model in self.components:
            for code_file in self.units(model):
                for unit, measures in code_file["units"].items():
                    entry = result.setdefault(
                        unit, {"owner": owner_key(model), "files": [], "lines": 0, "complexity": 0, "functions": []}
                    )
                    entry["files"].append(code_file["path"])
                    entry["lines"] += measures["lines"]
                    entry["complexity"] += measures["complexity"]
                    entry["functions"] += [f for f in code_file["functions"] if f["unit"] == unit]
        return result


def owner_key(model):
    """The owner of a model's findings: a component's design ID, an integration test's label."""
    return model["design"] if model["kind"] == "component" else model["label"]


# --- trace ---------------------------------------------------------------------------


def check_trace(ctx, findings):
    designs = {}
    for model in ctx.components:
        comp = model["design"]
        findings.extend(comp, model.get("problems", []))
        findings.extend(comp, (p for f in model["files"] for p in f["problems"]))
        designs[comp] = model["label"]
        if ctx.type_of(comp) != "comp":
            findings.add(comp, f"{model['label']}: design {comp} is not a component design item (.. comp::)")
            continue
        if not ctx.needs[comp].get("satisfies"):
            findings.add(comp, f"{comp}: satisfies no requirement")
        for code_file in ctx.units(model):
            for unit in code_file["units"]:
                if ctx.type_of(unit) != "unit":
                    findings.add(comp, f"{code_file['path']}: Unit {unit} is not a unit design item (.. unit::)")
                elif comp not in ctx.needs[unit].get("belongs_to", []):
                    findings.add(comp, f"{code_file['path']}: unit {unit} does not belong to the component's {comp}")
        own = {comp} | {u for f in ctx.units(model) for u in f["units"]}
        own |= {i for f in model["files"] for i in f["implements"]}
        for code_file in model["files"]:
            for test in code_file["tests"]:
                check_test(ctx, findings.add, comp, code_file, test, own)
        if not any(t["level"] == "component" for f in model["files"] for t in f["tests"]):
            findings.add(comp, f"{comp}: no component test (tests/*.rs)")
    for model in ctx.models:
        owner = owner_key(model)
        if model["kind"] == "integration_test":
            findings.extend(owner, model.get("problems", []))
            findings.extend(owner, (p for f in model["files"] for p in f["problems"]))
            for code_file in model["files"]:
                for test in code_file["tests"]:
                    check_test(ctx, findings.add, owner, code_file, test, None)
        for code_file in model["files"]:
            for nid in code_file["implements"]:
                if ctx.type_of(nid) not in ("mit", "ctrl"):
                    findings.add(owner, f"{code_file['path']}: Implements {nid}, which is no mitigation or control")
            for expect in code_file["expects"]:
                if not expect["reason"] or ctx.type_of(expect["reason"][0]) not in ("fm", "mit", "threat", "ctrl"):
                    findings.add(
                        owner,
                        f"{code_file['path']}:{expect['line']}: #[expect] reason must start with the ID of a "
                        "failure mode, mitigation, threat or control",
                    )
    measures = ctx.unit_measures()
    for need in ctx.of_type("comp"):
        if need["id"] not in designs:
            findings.add(None, f"{need['id']}: no Rust component (rust_component(design = ...)) implements it")
    for need in ctx.of_type("unit"):
        owner = ctx.owner_of(need["id"])
        if need["id"] not in measures:
            findings.add(owner, f"{need['id']}: no code names it (//! Unit: or /// Unit:)")
        if not any(t.get("level") == "unit" for t in ctx.back(need, "verifies")):
            findings.add(owner, f"{need['id']}: no unit test verifies it")
    counts = {kind: len(ctx.of_type(kind)) for kind in ("comp", "unit", "impl", "test")}
    print("Rust trace: " + ", ".join(f"{n} {kind}" for kind, n in counts.items()))


def check_test(ctx, add, owner, code_file, test, own):
    where = f"{code_file['path']}:{test['line']}: test {test['function']}"
    if not test["verifies"]:
        add(owner, f"{where}: no Verifies tag")
    if test["level"] == "unit" and not any(ctx.type_of(nid) == "unit" for nid in test["verifies"]):
        add(owner, f"{where}: a unit test names the unit it tests (Verifies: UNIT-...)")
    allowed = {
        "unit": ("unit", "mit", "ctrl"),
        "multi-unit": ("comp", "unit", "mit", "ctrl"),
        "component": ("comp", "mit", "ctrl"),
        "integration": ("req", "comp", "mit", "ctrl"),
    }.get(test["level"], ())
    for nid in test["verifies"]:
        kind = ctx.type_of(nid)
        if kind is None:
            add(owner, f"{where}: verifies unknown {nid}")
        elif kind not in allowed:
            add(owner, f"{where}: a {test['level']} test cannot verify a {kind} ({nid})")
        elif own is not None and kind != "req" and nid not in own:
            add(owner, f"{where}: verifies {nid}, which is not part of this component")
        elif test["level"] == "unit" and kind == "unit" and nid not in code_file["units"]:
            mine = ", ".join(code_file["units"]) or "none"
            add(owner, f"{where}: a unit test verifies the units of its file only ({mine}), not {nid}")


# --- complexity -------------------------------------------------------------------------


def check_complexity(ctx, findings):
    limits = ctx.config["complexity"]
    for model in ctx.components:
        for code_file in model["files"]:
            if code_file["role"] not in ("unit", "program"):
                continue
            function_limit = limits["low"] if code_file["role"] == "program" else limits["function"]
            for function in code_file["functions"]:
                if function["complexity"] > function_limit:
                    findings.add(
                        owner_key(model),
                        f"{code_file['path']}:{function['line']}: {function['name']} has complexity "
                        f"{function['complexity']} > {function_limit}",
                    )
    measures = ctx.unit_measures()
    for unit, measured in sorted(measures.items()):
        where = f"{unit} ({', '.join(measured['files'])})"
        if measured["complexity"] > limits["unit"]:
            findings.add(measured["owner"], f"{where}: unit complexity {measured['complexity']} > {limits['unit']}")
        if measured["lines"] > limits["unit_lines"]:
            findings.add(measured["owner"], f"{where}: {measured['lines']} lines of code > {limits['unit_lines']}")
    print(
        f"Rust complexity: {len(measures)} units; limits: function {limits['function']}, unit {limits['unit']}, "
        f"{limits['unit_lines']} lines, low {limits['low']}"
    )


# --- safety -------------------------------------------------------------------------------


def implemented_and_tested(ctx, need):
    """True when code implements a mitigation or control and a test verifies it."""
    code = [n for n in ctx.back(need, "implements") if n["type"] == "impl"]
    tests = [n for n in ctx.back(need, "verifies") if n["type"] == "test"]
    missing = [what for what, found in (("implementing code", code), ("test", tests)) if not found]
    return missing


def low_complexity(ctx, nid):
    """True when a unit stays within the low complexity limit."""
    low = ctx.config["complexity"]["low"]
    measured = ctx.unit_measures().get(nid)
    return measured is not None and all(f["complexity"] <= low for f in measured["functions"])


def check_safety(ctx, findings):
    for need in ctx.of_type("comp") + ctx.of_type("unit"):
        if not [n for n in ctx.back(need, "affects") if n["type"] == "fm"]:
            findings.add(
                ctx.owner_of(need["id"]),
                f"{need['id']}: no failure mode analyzed (.. fm:: with :affects: {need['id']})",
            )
    for fm in ctx.of_type("fm"):
        owner = ctx.owner_of(fm["id"])
        mitigations = [n for n in ctx.back(fm, "mitigates") if n["type"] == "mit"]
        for mit in mitigations:
            for missing in implemented_and_tested(ctx, mit):
                findings.add(owner, f"{fm['id']}: mitigation {mit['id']} has no {missing}")
        if mitigations:
            continue
        if fm.get("argument"):
            for nid in fm.get("affects", []):
                if ctx.type_of(nid) != "unit" or not low_complexity(ctx, nid):
                    findings.add(
                        owner,
                        f"{fm['id']}: the low-complexity argument holds only for units within the low "
                        f"limit ({ctx.config['complexity']['low']}); {nid} is not",
                    )
            continue
        findings.add(owner, f"{fm['id']}: open: neither a mitigation (.. mit:: :mitigates:) nor an :argument:")
    for model in ctx.components:
        for code_file in model["files"]:
            for function in code_file["functions"]:
                for nid in function["coverage_exempt"]:
                    if ctx.type_of(nid) != "fm" or not ctx.needs[nid].get("argument"):
                        findings.add(
                            owner_key(model),
                            f"{code_file['path']}:{function['line']}: Coverage-exempt {nid} is not a failure mode "
                            "with an :argument:",
                        )
    print(f"Rust safety analysis: {len(ctx.of_type('fm'))} failure modes, {len(ctx.of_type('mit'))} mitigations")


# --- security ----------------------------------------------------------------------------


def check_security(ctx, findings):
    categories = ctx.config["categories"]
    for threat in ctx.of_type("threat"):
        owner = ctx.owner_of(threat["id"])
        if threat.get("category") not in categories:
            findings.add(
                owner, f"{threat['id']}: category {threat.get('category')!r} is not one of {', '.join(categories)}"
            )
        controls = [n for n in ctx.back(threat, "mitigates") if n["type"] == "ctrl"]
        for ctrl in controls:
            for missing in implemented_and_tested(ctx, ctrl):
                findings.add(owner, f"{threat['id']}: control {ctrl['id']} has no {missing}")
        if not controls and not threat.get("not_applicable"):
            findings.add(owner, f"{threat['id']}: open: neither a control (.. ctrl:: :mitigates:) nor :not_applicable:")
    for comp in ctx.of_type("comp"):
        covered = {t.get("category") for t in ctx.back(comp, "affects") if t["type"] == "threat"}
        for category in categories:
            if category not in covered:
                findings.add(comp["id"], f"{comp['id']}: attack vector category {category} not analyzed (.. threat::)")
    print(f"Rust cybersecurity analysis: {len(ctx.of_type('threat'))} threats, {len(categories)} categories")


# --- coverage ------------------------------------------------------------------------------


def percent(measure):
    return 100.0 if not measure["count"] else 100.0 * measure["covered"] / measure["count"]


def shortfalls(results, thresholds):
    """The gaps of the coverage results to the thresholds: (level, target,
    message) each, the interface as a level of its own. coverage_again.py
    measures again what this names, so every threshold belongs here."""
    for result in results:
        for level, targets in sorted(result["levels"].items()):
            for target, measures in sorted(targets.items()):
                for kind in ("branches", "functions"):
                    value = percent(measures[kind])
                    if value < thresholds[level]:
                        yield (
                            level,
                            target,
                            f"{target}: {level} {kind} coverage {value:.1f} % < {thresholds[level]} % "
                            f"({measures[kind]['covered']}/{measures[kind]['count']})"
                            + "".join(f"; not covered: {u}" for u in measures["branches"].get("uncovered", [])),
                        )
    yield from interface_shortfalls(results, thresholds["interface"])


def check_coverage(ctx, findings):
    thresholds = ctx.config["coverage"]
    for _, target, message in shortfalls(ctx.coverage, thresholds):
        findings.add(ctx.owner_of_target(target), message)
    print(
        "Rust coverage thresholds: "
        + ", ".join(f"{level} {thresholds[level]} %" for level in LEVELS)
        + f", interface {thresholds['interface']} %"
    )


def interface_shortfalls(results, threshold):
    """Every function a component offers other crates is called by its
    component tests or by the integration tests."""
    offered, missed, reached = {}, {}, {}
    for result in results:
        levels = result["levels"]
        for target, measures in levels.get("component", {}).items():
            interface = measures.get("interface", {"count": 0, "missed": []})
            offered[target] = interface["count"]
            missed[target] = set(interface["missed"])
        for target, measures in levels.get("integration", {}).items():
            interface = measures.get("interface", {"missed": []})
            reached.setdefault(target, []).append(set(interface["missed"]))
    for target in sorted(offered):
        uncalled = set(missed[target])
        for integration_missed in reached.get(target, []):
            uncalled &= integration_missed
        count = offered[target]
        value = 100.0 if count == 0 else 100.0 * (count - len(uncalled)) / count
        if value < threshold:
            yield (
                "interface",
                target,
                f"{target}: interface coverage {value:.1f} % < {threshold} %, "
                f"not called by component or integration tests: {', '.join(sorted(uncalled))}",
            )


# --- clippy ----------------------------------------------------------------------------------


def clippy_owner(ctx, path):
    """The owner of a clippy output (<target>.clippy.out next to the target's outputs)."""
    package, _, base = path.rpartition("/")
    best, owner = -1, None
    for model in ctx.models:
        model_package, _, name = model["label"].removeprefix("//").partition(":")
        if model_package == package and base.startswith(name + ".") and len(name) > best:
            best, owner = len(name), owner_key(model)
    return owner


# Findings of the documentation sections a test needs not have: a test fails
# by panicking, and nobody calls it.
TEST_EXEMPT = re.compile(r"missing `# (Panics|Errors)` section")

# The level of a crate only tests use: its findings fail, but it is test code.
TEST_SUPPORT = "test-support"
# The checks that do not apply to test code.
TEST_SUPPORT_SKIPS = ("trace", "coverage", "safety", "security")
# Allowed in tests by clippy.toml: panicking (unwrap, expect, panic,
# indexing) and printing, and so no `# Panics` section.
TEST_CODE = re.compile(
    r"used `(unwrap|expect)\(\)`|`panic` should not be present|(indexing|slicing) may panic"
    r"|use of `e?print(ln)?!`|`dbg!` macro|missing `# Panics` section"
    r"|used unwrap or expect in a function|`panic!\(\)` or assertion in a function"
)


# The size of a function as clippy measures it, and how far a test may go:
# clippy.toml holds the limits of product code; a test tells its story in one
# function and its assertions count as branches, so it gets more room.
SIZE = re.compile(r"too many (lines|arguments) \((\d+)/|(cognitive complexity) of \((\d+)/")
TEST_LIMITS = {"lines": 60, "arguments": 6, "cognitive complexity": 15}


def small_enough_for_test(message):
    """True when a finding is about a function's size, within the limits of a test."""
    match = SIZE.search(message)
    if not match:
        return False
    kind, size = match.group(1) or match.group(3), match.group(2) or match.group(4)
    return int(size) <= TEST_LIMITS[kind]


def test_lines(ctx):
    """{path: test line ranges, or None for a whole test file} over all code models."""
    tests = {}
    for model in ctx.models:
        for code_file in model["files"]:
            whole = code_file["role"] not in ("unit", "program", "structural")
            tests[GENERATED.sub("", code_file["path"])] = None if whole else code_file.get("test_ranges", [])
    return tests


GENERATED = re.compile(r"^bazel-out/[^/]+/bin/")


def in_test(tests, path, line):
    """True when a line of a file is test code; a generated file counts as its source."""
    path = GENERATED.sub("", path)
    if path not in tests:
        return False
    ranges = tests[path]
    return ranges is None or any(start <= line <= end for start, end in ranges)


def check_clippy(ctx, findings):
    found = {}  # the library and its tests lint the same files: each finding once
    tests = test_lines(ctx)
    for path in ctx.clippy:
        owner = clippy_owner(ctx, path)
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            match = CLIPPY_LINE.match(ANSI_COLOR.sub("", line))
            if not match:
                continue
            source, number, message = match.group(1), int(match.group(2)), match.group(4)
            if TEST_EXEMPT.search(message) and in_test(tests, source, number):
                continue
            test_code = ctx.levels.get(owner) == TEST_SUPPORT or in_test(tests, source, number)
            if test_code and small_enough_for_test(message):
                continue
            found.setdefault(f"{source}:{number}: {message}", owner)
    for message, owner in sorted(found.items()):
        findings.add(owner, message)
    print(f"Rust static analysis: {len(ctx.clippy)} clippy runs, {len(found)} findings")


CHECKS = {
    "trace": check_trace,
    "complexity": check_complexity,
    "safety": check_safety,
    "security": check_security,
    "coverage": check_coverage,
    "clippy": check_clippy,
}


def main(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument("check", choices=sorted(CHECKS))
    parser.add_argument("--needs", required=True)
    parser.add_argument("--config", default="")
    parser.add_argument("--code-manifest", required=True)
    parser.add_argument("--coverage-manifest")
    parser.add_argument("--clippy-manifest")
    args = parser.parse_args(argv[1:])
    args.code = read_manifest(args.code_manifest)
    args.coverage = read_manifest(args.coverage_manifest) if args.coverage_manifest else []
    args.clippy = read_manifest(args.clippy_manifest) if args.clippy_manifest else []
    findings = Findings()
    ctx = Context(args, findings)
    CHECKS[args.check](ctx, findings)
    kept = ctx.kept(args.check, findings)
    failing = [m for owner, m in kept if ctx.enforced(owner)]
    reported = [(owner, m) for owner, m in kept if not ctx.enforced(owner)]
    for message in failing:
        print("FAIL  " + message)
    for owner, message in reported:
        print(f"DEV   {message}  ({owner} in development)")
    print(f"{len(failing)} finding(s); {len(reported)} more in components in development")
    return 1 if failing else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
