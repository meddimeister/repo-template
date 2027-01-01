"""Measures again what a coverage result misses of the thresholds.

coverage_again.py --measured <result.json> [--other <result.json>]...
                  --config <project.rust.toml> <the arguments of coverage.py>

coverage.py's result may come from the shared cache, measured in another
working copy. Code it covers was covered: these tests, on these inputs, ran
it. Code it misses may have been missed only because that machine was busy.
So the results the coverage check would reject (check.py, shortfalls) are
measured here again and replaced; this step's own result is never shared
(coverage.bzl). Without a shortfall it runs no test.

--other names the results the interface is judged with: a function counts as
called when the component tests or the integration tests call it.
"""

import json
import sys
from pathlib import Path

from tools.rust.check import Findings, load_config, shortfalls
from tools.rust.coverage import arguments, finish, measure_levels


def again(measured, others, thresholds):
    """The (level, unit) of the result measured to measure again."""
    short = set()
    for level, target, _ in shortfalls([measured, *others], thresholds):
        levels = ["component", "integration"] if level == "interface" else [level]
        short |= {(name, target) for name in levels if target in measured["levels"].get(name, {})}
    return short


def main():
    parser = arguments()
    parser.add_argument("--measured", required=True)
    parser.add_argument("--other", action="append", default=[])
    parser.add_argument("--config", required=True)
    tools = parser.parse_args()
    measured, *others = [json.loads(Path(p).read_text(encoding="utf-8")) for p in [tools.measured, *tools.other]]
    # A wrong limit is a finding of the checks, not of this step.
    thresholds = load_config(tools.config, Findings())["coverage"]
    levels, outcomes, failures = measured["levels"], measured["tests"], []
    short = again(measured, others, thresholds)
    if short:
        print("Measuring again:", ", ".join(f"{unit} ({level})" for level, unit in sorted(short)))
        new_levels, new_outcomes, failures = measure_levels(tools, only=short)
        for level, results in new_levels.items():
            levels[level] |= results
        outcomes |= new_outcomes
    return finish(tools.out, levels, outcomes, failures)


if __name__ == "__main__":
    sys.exit(main())
