"""The checks of the Rust quality process, over the specification and the code.

check.py <check> --needs <needs.json> --config <project.rust.toml>
         [--code <code.json>]... [--coverage <coverage.json>]...

<check> is one of:

  trace       components, units and tests trace to the specification and
              back (REQ-RUST-DESIGN-ITEMS, -UNIT-IN-CODE, -TEST-LEVELS, -TEST-TRACE)
  complexity  functions and units stay within their limits (REQ-RUST-COMPLEXITY)
  safety      every component and unit has a closed failure-mode analysis
              (REQ-RUST-SAFETY-ANALYSIS)
  security    every component covers every attack vector category with
              closed threats (REQ-RUST-SECURITY-ANALYSIS)
  coverage    every test level reaches its coverage threshold (REQ-RUST-COVERAGE)

Each prints what it checked and every finding, and fails on a finding. The
limits are the template's defaults, made stricter by project.rust.toml.
"""

import argparse
import json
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
    "coverage": {"unit": 100, "multi-unit": 0, "component": 0, "integration": 0},
}

LEVELS = ["unit", "multi-unit", "component", "integration"]


def load_config(path, findings):
    """The limits: the defaults, made stricter (never looser) by the project."""
    data = tomllib.loads(Path(path).read_text(encoding="utf-8")) if path else {}
    config = {section: dict(values) for section, values in DEFAULTS.items()}
    for key, value in data.get("complexity", {}).items():
        if key not in config["complexity"]:
            findings.append(f"project.rust.toml: unknown complexity limit {key}")
        elif value > DEFAULTS["complexity"][key]:
            default = DEFAULTS["complexity"][key]
            findings.append(f"project.rust.toml: complexity {key} = {value} is looser than the template's {default}")
        else:
            config["complexity"][key] = value
    for key, value in data.get("coverage", {}).items():
        if key not in config["coverage"]:
            findings.append(f"project.rust.toml: unknown coverage level {key}")
        elif value < DEFAULTS["coverage"][key]:
            findings.append(
                f"project.rust.toml: coverage {key} = {value} is looser than the template's {DEFAULTS['coverage'][key]}"
            )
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

    def of_type(self, kind):
        return [n for n in self.needs.values() if n["type"] == kind]

    def type_of(self, nid):
        return self.needs.get(nid, {}).get("type")

    def back(self, need, link):
        return [self.needs[i] for i in need.get(link + "_back", []) if i in self.needs]

    def units(self, model):
        return [f for f in model["files"] if f["role"] == "unit"]

    def unit_measures(self):
        """{unit: {files, lines, complexity, functions}} over all components' unit files."""
        result = {}
        for model in self.components:
            for code_file in self.units(model):
                for unit, measures in code_file["units"].items():
                    entry = result.setdefault(unit, {"files": [], "lines": 0, "complexity": 0, "functions": []})
                    entry["files"].append(code_file["path"])
                    entry["lines"] += measures["lines"]
                    entry["complexity"] += measures["complexity"]
                    entry["functions"] += [f for f in code_file["functions"] if f["unit"] == unit]
        return result


# --- trace ---------------------------------------------------------------------------


def check_trace(ctx, findings):
    designs = {}
    for model in ctx.components:
        findings.extend(p for f in model["files"] for p in f["problems"])
        comp = model["design"]
        designs[comp] = model["label"]
        if ctx.type_of(comp) != "comp":
            findings.append(f"{model['label']}: design {comp} is not a component design item (.. comp::)")
            continue
        if not ctx.needs[comp].get("satisfies"):
            findings.append(f"{comp}: satisfies no requirement")
        for code_file in ctx.units(model):
            for unit in code_file["units"]:
                if ctx.type_of(unit) != "unit":
                    findings.append(f"{code_file['path']}: Unit {unit} is not a unit design item (.. unit::)")
                elif comp not in ctx.needs[unit].get("belongs_to", []):
                    findings.append(f"{code_file['path']}: unit {unit} does not belong to the component's {comp}")
        own = {comp} | {u for f in ctx.units(model) for u in f["units"]}
        own |= {i for f in model["files"] for i in f["implements"]}
        for code_file in model["files"]:
            for test in code_file["tests"]:
                check_test(ctx, findings, code_file, test, own)
        if not any(t["level"] == "component" for f in model["files"] for t in f["tests"]):
            findings.append(f"{comp}: no component test (tests/*.rs)")
    for model in ctx.models:
        if model["kind"] == "integration_test":
            findings.extend(p for f in model["files"] for p in f["problems"])
            for code_file in model["files"]:
                for test in code_file["tests"]:
                    check_test(ctx, findings, code_file, test, None)
        for code_file in model["files"]:
            for nid in code_file["implements"]:
                if ctx.type_of(nid) not in ("mit", "ctrl"):
                    findings.append(f"{code_file['path']}: Implements {nid}, which is no mitigation or control")
            for expect in code_file["expects"]:
                if not expect["reason"] or ctx.type_of(expect["reason"][0]) not in ("fm", "mit", "threat", "ctrl"):
                    findings.append(
                        f"{code_file['path']}:{expect['line']}: #[expect] reason must start with the ID of a "
                        "failure mode, mitigation, threat or control"
                    )
    measures = ctx.unit_measures()
    for need in ctx.of_type("comp"):
        if need["id"] not in designs:
            findings.append(f"{need['id']}: no Rust component (rust_component(design = ...)) implements it")
    for need in ctx.of_type("unit"):
        if need["id"] not in measures:
            findings.append(f"{need['id']}: no code names it (//! Unit: or /// Unit:)")
        if not any(t.get("level") == "unit" for t in ctx.back(need, "verifies")):
            findings.append(f"{need['id']}: no unit test verifies it")
    counts = {kind: len(ctx.of_type(kind)) for kind in ("comp", "unit", "impl", "test")}
    print("Rust trace: " + ", ".join(f"{n} {kind}" for kind, n in counts.items()))


def check_test(ctx, findings, code_file, test, own):
    where = f"{code_file['path']}:{test['line']}: test {test['function']}"
    if not test["verifies"]:
        findings.append(f"{where}: no Verifies tag")
    if test["level"] == "unit" and not any(ctx.type_of(nid) == "unit" for nid in test["verifies"]):
        findings.append(f"{where}: a unit test names the unit it tests (Verifies: UNIT-...)")
    allowed = {
        "unit": ("unit", "mit", "ctrl"),
        "multi-unit": ("comp", "unit", "mit", "ctrl"),
        "component": ("comp", "mit", "ctrl"),
        "integration": ("req", "comp", "mit", "ctrl"),
    }.get(test["level"], ())
    for nid in test["verifies"]:
        kind = ctx.type_of(nid)
        if kind is None:
            findings.append(f"{where}: verifies unknown {nid}")
        elif kind not in allowed:
            findings.append(f"{where}: a {test['level']} test cannot verify a {kind} ({nid})")
        elif own is not None and kind != "req" and nid not in own:
            findings.append(f"{where}: verifies {nid}, which is not part of this component")
        elif test["level"] == "unit" and kind == "unit" and nid not in code_file["units"]:
            mine = ", ".join(code_file["units"]) or "none"
            findings.append(f"{where}: a unit test verifies the units of its file only ({mine}), not {nid}")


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
                    findings.append(
                        f"{code_file['path']}:{function['line']}: {function['name']} has complexity "
                        f"{function['complexity']} > {function_limit}"
                    )
    measures = ctx.unit_measures()
    for unit, measured in sorted(measures.items()):
        where = f"{unit} ({', '.join(measured['files'])})"
        if measured["complexity"] > limits["unit"]:
            findings.append(f"{where}: unit complexity {measured['complexity']} > {limits['unit']}")
        if measured["lines"] > limits["unit_lines"]:
            findings.append(f"{where}: {measured['lines']} lines of code > {limits['unit_lines']}")
    print(
        f"Rust complexity: {len(measures)} units; limits: function {limits['function']}, unit {limits['unit']}, "
        f"{limits['unit_lines']} lines, low {limits['low']}"
    )


# --- safety -------------------------------------------------------------------------------


def implemented_and_tested(ctx, need):
    """Whether code implements a mitigation or control and a test verifies it."""
    code = [n for n in ctx.back(need, "implements") if n["type"] == "impl"]
    tests = [n for n in ctx.back(need, "verifies") if n["type"] == "test"]
    missing = [what for what, found in (("implementing code", code), ("test", tests)) if not found]
    return missing


def low_complexity(ctx, nid):
    """Whether a unit stays within the low complexity limit."""
    low = ctx.config["complexity"]["low"]
    measured = ctx.unit_measures().get(nid)
    return measured is not None and all(f["complexity"] <= low for f in measured["functions"])


def check_safety(ctx, findings):
    for need in ctx.of_type("comp") + ctx.of_type("unit"):
        if not [n for n in ctx.back(need, "affects") if n["type"] == "fm"]:
            findings.append(f"{need['id']}: no failure mode analyzed (.. fm:: with :affects: {need['id']})")
    for fm in ctx.of_type("fm"):
        mitigations = [n for n in ctx.back(fm, "mitigates") if n["type"] == "mit"]
        for mit in mitigations:
            for missing in implemented_and_tested(ctx, mit):
                findings.append(f"{fm['id']}: mitigation {mit['id']} has no {missing}")
        if mitigations:
            continue
        if fm.get("argument"):
            for nid in fm.get("affects", []):
                if ctx.type_of(nid) != "unit" or not low_complexity(ctx, nid):
                    findings.append(
                        f"{fm['id']}: the low-complexity argument holds only for units within the low "
                        f"limit ({ctx.config['complexity']['low']}); {nid} is not"
                    )
            continue
        findings.append(f"{fm['id']}: open: neither a mitigation (.. mit:: :mitigates:) nor an :argument:")
    for model in ctx.components:
        for code_file in model["files"]:
            for function in code_file["functions"]:
                for nid in function["coverage_exempt"]:
                    if ctx.type_of(nid) != "fm" or not ctx.needs[nid].get("argument"):
                        findings.append(
                            f"{code_file['path']}:{function['line']}: Coverage-exempt {nid} is not a failure mode "
                            "with an :argument:"
                        )
    print(f"Rust safety analysis: {len(ctx.of_type('fm'))} failure modes, {len(ctx.of_type('mit'))} mitigations")


# --- security ----------------------------------------------------------------------------


def check_security(ctx, findings):
    categories = ctx.config["categories"]
    for threat in ctx.of_type("threat"):
        if threat.get("category") not in categories:
            findings.append(
                f"{threat['id']}: category {threat.get('category')!r} is not one of {', '.join(categories)}"
            )
        controls = [n for n in ctx.back(threat, "mitigates") if n["type"] == "ctrl"]
        for ctrl in controls:
            for missing in implemented_and_tested(ctx, ctrl):
                findings.append(f"{threat['id']}: control {ctrl['id']} has no {missing}")
        if not controls and not threat.get("not_applicable"):
            findings.append(f"{threat['id']}: open: neither a control (.. ctrl:: :mitigates:) nor :not_applicable:")
    for comp in ctx.of_type("comp"):
        covered = {t.get("category") for t in ctx.back(comp, "affects") if t["type"] == "threat"}
        for category in categories:
            if category not in covered:
                findings.append(f"{comp['id']}: attack vector category {category} not analyzed (.. threat::)")
    print(f"Rust cybersecurity analysis: {len(ctx.of_type('threat'))} threats, {len(categories)} categories")


# --- coverage ------------------------------------------------------------------------------


def percent(measure):
    return 100.0 if not measure["count"] else 100.0 * measure["covered"] / measure["count"]


def check_coverage(ctx, findings):
    thresholds = ctx.config["coverage"]
    for result in ctx.coverage:
        for level, targets in sorted(result["levels"].items()):
            for target, measures in sorted(targets.items()):
                for kind in ("branches", "functions"):
                    value = percent(measures[kind])
                    if value < thresholds[level]:
                        findings.append(
                            f"{target}: {level} {kind} coverage {value:.1f} % < {thresholds[level]} % "
                            f"({measures[kind]['covered']}/{measures[kind]['count']})"
                        )
    print("Rust coverage thresholds: " + ", ".join(f"{level} {thresholds[level]} %" for level in LEVELS))


CHECKS = {
    "trace": check_trace,
    "complexity": check_complexity,
    "safety": check_safety,
    "security": check_security,
    "coverage": check_coverage,
}


def main(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument("check", choices=sorted(CHECKS))
    parser.add_argument("--needs", required=True)
    parser.add_argument("--config", default="")
    parser.add_argument("--code-manifest", required=True)
    parser.add_argument("--coverage-manifest")
    args = parser.parse_args(argv[1:])
    args.code = read_manifest(args.code_manifest)
    args.coverage = read_manifest(args.coverage_manifest) if args.coverage_manifest else []
    findings = []
    ctx = Context(args, findings)
    CHECKS[args.check](ctx, findings)
    for finding in findings:
        print("FAIL  " + finding)
    print(f"{len(findings)} finding(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
