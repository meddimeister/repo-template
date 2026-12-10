"""Runs instrumented Rust tests level by level and measures their coverage.

coverage.py --out <coverage.json> --profdata <llvm-profdata> --cov <llvm-cov>
            --code <code.json>... [--unit-binary <test binary>]
            [--component-binary <test binary>]... [--integration-binary <test binary>]...
            [--object <program>]...

The binaries are built with branch coverage (coverage.bzl). Per level:

  unit         the unit test binary, once per unit with that unit's tests
               only; counts that unit's file
  multi-unit   the unit test binary with the multi-unit tests; counts every
               unit of the component
  component    every component test binary; counts every unit of the component
  integration  every integration test binary; counts every unit of every
               component in --code

Branches and functions inside #[cfg(test)] modules or in functions with a
Coverage-exempt tag are not counted. Test outcomes are recorded, not
enforced (//:rust.test fails on a failing test), so the report shows them.
"""

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

RESULT = re.compile(r"^test (\S+) \.\.\. (ok|FAILED|ignored)", re.M)


def run_tests(binary, filters, profile_dir, outcomes):
    """Runs a test binary in its runfiles tree; returns its profile files."""
    runfiles = Path(binary + ".runfiles")
    cwd = runfiles / "_main" if (runfiles / "_main").is_dir() else Path.cwd()
    profile_dir.mkdir(parents=True, exist_ok=True)
    env = {
        "LLVM_PROFILE_FILE": str(profile_dir.resolve() / "%p-%m.profraw"),
        "RUST_TEST_THREADS": "1",
    }
    if runfiles.is_dir():
        env["RUNFILES_DIR"] = str(runfiles.resolve())
    args = [str(Path(binary).resolve()), *(["--exact", *filters] if filters else [])]
    result = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, check=False)
    for name, outcome in RESULT.findall(result.stdout):
        outcomes[f"{Path(binary).name}::{name}"] = outcome
    return sorted(profile_dir.glob("*.profraw"))


def export(profiles, objects, tools, work):
    """Merges the profiles and exports llvm-cov's JSON for the objects."""
    if not profiles:
        return {"files": [], "functions": []}
    merged = work / "merged.profdata"
    subprocess.run([tools.profdata, "merge", "-sparse", *map(str, profiles), "-o", str(merged)], check=True)
    command = [tools.cov, "export", "-format=text", f"-instr-profile={merged}", objects[0]]
    for extra in objects[1:]:
        command += ["-object", extra]
    result = subprocess.run(command, check=True, capture_output=True, text=True)
    data = json.loads(result.stdout)["data"][0]
    return {"files": data.get("files", []), "functions": data.get("functions", [])}


def skipped_lines(code_file):
    """Line ranges not counted in a unit file: test modules, exempt functions."""
    ranges = [tuple(r) for r in code_file["test_ranges"]]
    ranges += [(f["line"], f["end"]) for f in code_file["functions"] if f["coverage_exempt"]]
    return ranges


def inside(line, ranges):
    return any(start <= line <= end for start, end in ranges)


def measure(exported, code_files):
    """Branch and function coverage of each unit file, from llvm-cov's export."""
    result = {}
    for code_file in code_files:
        path, ranges = code_file["path"], skipped_lines(code_file)
        branches = covered_branches = 0
        for entry in exported["files"]:
            if not entry["filename"].endswith(path):
                continue
            for branch in entry.get("branches", []):
                if inside(branch[0], ranges):
                    continue
                branches += 2
                covered_branches += (branch[4] > 0) + (branch[5] > 0)
        counted = [f for f in code_file["functions"] if not f["coverage_exempt"]]
        hit = set()
        for function in exported["functions"]:
            names = function.get("filenames", [])
            if not names or not names[0].endswith(path) or not function.get("regions"):
                continue
            line = function["regions"][0][0]
            for code_function in counted:
                if code_function["line"] <= line <= code_function["end"] and function["count"] > 0:
                    hit.add(code_function["name"])
        functions = {f["name"]: f["name"] in hit for f in counted}
        result[path] = {
            "branches": {"count": branches, "covered": covered_branches},
            "functions": {"count": len(functions), "covered": sum(functions.values())},
        }
    return result


def units_of(model, program=False):
    """The files a level counts: the units, and at integration the program."""
    return [f for f in model["files"] if f["role"] == "unit" or (program and f["role"] == "program")]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--profdata", required=True)
    parser.add_argument("--cov", required=True)
    parser.add_argument("--code", action="append", default=[])
    parser.add_argument("--unit-binary")
    parser.add_argument("--component-binary", action="append", default=[])
    parser.add_argument("--integration-binary", action="append", default=[])
    parser.add_argument("--object", action="append", default=[])
    tools = parser.parse_args()

    models = [json.loads(Path(p).read_text(encoding="utf-8")) for p in tools.code]
    components = [m for m in models if m["kind"] == "component"]
    outcomes, levels = {}, {}
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)

        def level(name, binary_filters, files):
            profiles, objects = [], []
            for index, (binary, filters) in enumerate(binary_filters):
                profiles += run_tests(binary, filters, work / name / str(index), outcomes)
                objects.append(binary)
            objects += [o for o in tools.object if o not in objects]
            if not objects:
                return {}
            (work / name).mkdir(parents=True, exist_ok=True)
            return measure(export(profiles, objects, tools, work / name), files)

        if tools.unit_binary:
            for model in components:
                units = {}
                for code_file in units_of(model):
                    tests = [t["name"] for t in code_file["tests"] if t["level"] == "unit"]
                    if tests:
                        units.update(level(f"unit-{len(units)}", [(tools.unit_binary, tests)], [code_file]))
                    else:
                        units.update(measure({"files": [], "functions": []}, [code_file]))
                levels["unit"] = units
                multi = [t["name"] for f in model["files"] for t in f["tests"] if t["level"] == "multi-unit"]
                levels["multi-unit"] = (
                    level("multi-unit", [(tools.unit_binary, multi)], units_of(model))
                    if multi
                    else measure({"files": [], "functions": []}, units_of(model))
                )
                levels["component"] = level(
                    "component", [(b, []) for b in tools.component_binary], units_of(model)
                ) or measure({"files": [], "functions": []}, units_of(model))
        if tools.integration_binary:
            files = [f for m in components for f in units_of(m, program=True)]
            levels["integration"] = level("integration", [(b, []) for b in tools.integration_binary], files)

    with open(tools.out, "w", encoding="utf-8") as f:
        json.dump({"levels": levels, "tests": outcomes}, f, indent=1, sort_keys=True)
        f.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
