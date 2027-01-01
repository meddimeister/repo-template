"""Runs instrumented Rust tests level by level and measures their coverage.

coverage.py --out <coverage.json> --profdata <llvm-profdata> --cov <llvm-cov>
            --code <code.json>... [--unit-binary <test binary>]
            [--component-binary <test binary>]... [--integration-binary <test binary>]...
            [--object <program>]... [--jobs <n>]

The binaries are built with branch coverage (coverage.bzl). Per level:

  unit         the unit test binary, once per unit with the unit tests whose
               Verifies tag names that unit; counts that unit's functions
  multi-unit   the unit test binary with the multi-unit tests; counts every
               unit of the component
  component    every component test binary; counts every unit of the component
  integration  every integration test binary; counts every unit of every
               component in --code, and the programs

The runs are independent of each other, each with its own profiles and
temporary directory; --jobs of them run at the same time.

Each level also records the interface: the functions a unit offers outside
its crate (pub, in pub modules or inherent impls) and which of them its
tests did not call.

Results are keyed by unit (UNIT-...), a program by its file. A unit is the
functions its Unit tags give it, in whichever files; a branch counts for the
innermost function around it. Test code and functions with a Coverage-exempt
tag are not counted.

A failing test, or one that runs longer than TEST_LIMIT, fails the run with
the test's output once every level ran: what a failing test covers says
nothing, and a result that is not written is measured again by the next
build. So a written result only has tests that passed or are ignored.
"""

import argparse
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RESULT = re.compile(r"^test (\S+) \.\.\. (ok|ignored)", re.M)
STARTED = re.compile(r"^test (\S+)(?: - should panic)? \.\.\. ", re.M)

TEST_LIMIT = 300  # seconds one test may run: Bazel's default for a whole test target

ENVIRONMENTS = {}  # binary -> the environment its test runs with


def wait(process, output):
    """Waits for a test binary that runs one test after the other and writes to
    the file output. Kills it, with every process it started, when one test
    runs longer than TEST_LIMIT; returns that test's name, else None."""
    test, since = "(before the first test)", time.monotonic()
    while True:
        try:
            process.wait(timeout=1)
            return None
        except subprocess.TimeoutExpired:
            started = STARTED.findall(output.read_text(encoding="utf-8", errors="replace"))
        if started and started[-1] != test:
            test, since = started[-1], time.monotonic()
        elif time.monotonic() - since > TEST_LIMIT:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()
            return test


def run_tests(binary, filters, profile_dir, outcomes, failures):
    """Runs a test binary in its runfiles tree, in its test's environment and
    with a temporary directory of its own; returns its profile files. Adds
    what went wrong, with the output, to failures."""
    runfiles = Path(binary + ".runfiles")
    cwd = runfiles / "_main" if (runfiles / "_main").is_dir() else Path.cwd()
    profile_dir.mkdir(parents=True, exist_ok=True)
    # As under `bazel test`: without it, coverage actions that run at the same
    # time share the user's temporary directory and see each other's files.
    scratch = profile_dir.resolve() / "tmp"
    scratch.mkdir(exist_ok=True)
    env = {
        **ENVIRONMENTS.get(binary, {}),
        "LLVM_PROFILE_FILE": str(profile_dir.resolve() / "%p-%m.profraw"),
        "RUST_TEST_THREADS": "1",
        "TEST_TMPDIR": str(scratch),
        "TMPDIR": str(scratch),
    }
    if runfiles.is_dir():
        env["RUNFILES_DIR"] = str(runfiles.resolve())
    args = [str(Path(binary).resolve()), *(["--exact", *filters] if filters else [])]
    output = profile_dir / "output.txt"  # a file: a process the test leaves behind cannot block it
    with output.open("wb") as out:
        process = subprocess.Popen(args, cwd=cwd, env=env, stdout=out, stderr=out, start_new_session=True)
        stuck = wait(process, output)
    text = output.read_text(encoding="utf-8", errors="replace")
    name = Path(binary).name
    if stuck:
        failures.append(f"{name}: test {stuck} ran longer than {TEST_LIMIT} s and was stopped\n{text}")
    elif process.returncode != 0:
        failures.append(f"{name}: failed (exit code {process.returncode})\n{text}")
    for test, outcome in RESULT.findall(text):
        outcomes[f"{name}::{test}"] = outcome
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


def innermost(functions, line):
    """The innermost function around a line, or None."""
    around = [f for f in functions if f["line"] <= line <= f["end"]]
    return min(around, key=lambda f: f["end"] - f["line"]) if around else None


def measure_part(exported, path, functions, counted):
    """Branches and hit functions of one file, for the functions in counted."""
    branches = covered = 0
    uncovered = []  # path:line of each branch not taken both ways
    names = {f["name"] for f in counted}
    for entry in exported["files"]:
        if not entry["filename"].endswith(path):
            continue
        for branch in entry.get("branches", []):
            owner = innermost(functions, branch[0])
            if owner is None or owner["name"] not in names:
                continue
            branches += 2
            covered += (branch[4] > 0) + (branch[5] > 0)
            if not (branch[4] > 0 and branch[5] > 0):
                uncovered.append(f"{path}:{branch[0]}")
    hit = set()  # names of the counted functions that ran
    for function in exported["functions"]:
        files = function.get("filenames", [])
        if not files or not files[0].endswith(path) or not function.get("regions") or function["count"] <= 0:
            continue
        owner = innermost(functions, function["regions"][0][0])
        if owner is not None and owner["name"] in names:
            hit.add(owner["name"])
    missed = sorted(f["name"] for f in counted if f.get("public") and f["name"] not in hit)
    offered = sum(1 for f in counted if f.get("public"))
    uncovered += [f"{path}:{name} (not run)" for name in sorted(names - hit)]
    return branches, covered, len(names), len(hit), offered, missed, uncovered


def measure(exported, targets):
    """Coverage per target: {key: [(path, functions, counted)]}. Interface:
    the functions offered outside the crate, and those not called."""
    result = {}
    for key, parts in targets.items():
        totals, missed, uncovered = [0, 0, 0, 0, 0], [], []
        for path, functions, counted in parts:
            *numbers, part_missed, part_uncovered = measure_part(exported, path, functions, counted)
            totals = [a + b for a, b in zip(totals, numbers, strict=True)]
            missed += [f"{path}:{name}" for name in part_missed]
            uncovered += part_uncovered
        result[key] = {
            "branches": {"count": totals[0], "covered": totals[1], "uncovered": sorted(set(uncovered))},
            "functions": {"count": totals[2], "covered": totals[3]},
            "interface": {"count": totals[4], "covered": totals[4] - len(missed), "missed": missed},
        }
    return result


def targets_of(model, program=False, only=None):
    """The functions a level counts: per unit its functions; at integration each program file."""
    targets = {}
    for code_file in model["files"]:
        functions = code_file["functions"]
        counted = [f for f in functions if not f["coverage_exempt"]]
        if code_file["role"] == "unit":
            for unit in code_file["units"]:
                if only is None or unit == only:
                    mine = [f for f in counted if f["unit"] == unit]
                    targets.setdefault(unit, []).append((code_file["path"], functions, mine))
        elif program and code_file["role"] == "program":
            targets[code_file["path"]] = [(code_file["path"], functions, counted)]
    return targets


NOTHING = {"files": [], "functions": []}


def arguments():
    """The command line both steps share (coverage.bzl)."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--profdata", required=True)
    parser.add_argument("--cov", required=True)
    parser.add_argument("--code", action="append", default=[])
    parser.add_argument("--unit-binary")
    parser.add_argument("--component-binary", action="append", default=[])
    parser.add_argument("--integration-binary", action="append", default=[])
    parser.add_argument("--object", action="append", default=[])
    parser.add_argument("--env", action="append", default=[], help="BINARY=KEY=VALUE")
    parser.add_argument("--jobs", type=int, default=1)
    return parser


def measure_levels(tools, only=None):
    """Runs the tests and measures every level, or with only, a set of
    (level, unit), just the runs that measure one of them. Returns the levels,
    the tests' outcomes and what failed."""

    def wanted(level, units):
        return only is None or any((level, unit) in only for unit in units)

    for entry in tools.env:
        binary, key, value = entry.split("=", 2)
        ENVIRONMENTS.setdefault(binary, {})[key] = value

    models = [json.loads(Path(p).read_text(encoding="utf-8")) for p in tools.code]
    components = [m for m in models if m["kind"] == "component"]
    outcomes, levels, failures = {}, {}, []
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(tools.jobs) as pool:
        work = Path(tmp)

        def level(name, binary_filters, files):
            profiles, objects = [], []
            for index, (binary, filters) in enumerate(binary_filters):
                profiles += run_tests(binary, filters, work / name / str(index), outcomes, failures)
                objects.append(binary)
            objects += [o for o in tools.object if o not in objects]
            if not objects or failures:  # nothing to measure, or not worth it
                return {}
            (work / name).mkdir(parents=True, exist_ok=True)
            return measure(export(profiles, objects, tools, work / name), files)

        def unit_tests_of(model, unit):
            return [
                t["name"] for f in model["files"] for t in f["tests"] if t["level"] == "unit" and unit in t["verifies"]
            ]

        def measured(name, binary_filters, files):
            """A level's results, or what having no test for it means."""
            return (level(name, binary_filters, files) if binary_filters else {}) or measure(NOTHING, files)

        runs = {}  # level -> its runs, each with the results of some units
        if tools.unit_binary:
            for model in components:
                units = sorted(targets_of(model))
                runs["unit"] = []
                for index, unit in enumerate(units):
                    if not wanted("unit", [unit]):
                        continue
                    tests = unit_tests_of(model, unit)
                    binary = [(tools.unit_binary, tests)] if tests else []
                    runs["unit"].append(pool.submit(measured, f"unit-{index}", binary, targets_of(model, only=unit)))
                if wanted("multi-unit", units):
                    multi = [t["name"] for f in model["files"] for t in f["tests"] if t["level"] == "multi-unit"]
                    binary = [(tools.unit_binary, multi)] if multi else []
                    runs["multi-unit"] = [pool.submit(measured, "multi-unit", binary, targets_of(model))]
                if wanted("component", units):
                    binaries = [(b, []) for b in tools.component_binary]
                    runs["component"] = [pool.submit(measured, "component", binaries, targets_of(model))]
        if tools.integration_binary:
            targets = {}
            for model in components:
                targets.update(targets_of(model, program=True))
            if wanted("integration", targets):
                binaries = [(b, []) for b in tools.integration_binary]
                runs["integration"] = [pool.submit(level, "integration", binaries, targets)]
        for name, parts in runs.items():
            levels[name] = {unit: result for part in parts for unit, result in part.result().items()}
    return levels, outcomes, failures


def finish(out, levels, outcomes, failures):
    """Writes the result, or says what failed; returns the exit code."""
    if failures:
        print("Coverage not measured: tests failed in the coverage build.\n", file=sys.stderr)
        print("\n".join(failures), file=sys.stderr)
        return 1
    with open(out, "w", encoding="utf-8") as f:
        json.dump({"levels": levels, "tests": outcomes}, f, indent=1, sort_keys=True)
        f.write("\n")
    return 0


def main():
    tools = arguments().parse_args()
    return finish(tools.out, *measure_levels(tools))


if __name__ == "__main__":
    sys.exit(main())
