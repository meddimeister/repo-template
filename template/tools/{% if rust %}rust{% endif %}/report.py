"""The quality report of the Rust code, and the model it is a view of.

report.py --needs <needs.json> --config <project.rust.toml> --model <model.json>
          --html <report.html> [--code <code.json>]... [--coverage <coverage.json>]...

model.json is the specification's needs.json (with the code's needs, which
it imports) plus the results: on each unit need and each program's code need
its coverage per test level, on each test need its outcome. One file in one standardized format, for
queries (REQ-RUST-ONE-FORMAT). report.html shows it for people: the checks'
findings, then per component its units, tests, coverage and analyses.
"""

import argparse
import contextlib
import html
import io
import json
import sys
from pathlib import Path
from types import SimpleNamespace

from tools.rust import check
from tools.rust.needs import code_need_id, test_need_id

STYLE = """
body { font: 14px/1.45 system-ui, sans-serif; margin: 2rem auto; max-width: 70rem; color: #222; }
h1 { font-size: 1.6rem; } h2 { font-size: 1.25rem; margin-top: 2rem; } h3 { font-size: 1.05rem; }
table { border-collapse: collapse; margin: .5rem 0 1rem; width: 100%; }
th, td { border: 1px solid #ddd; padding: .25rem .5rem; text-align: left; vertical-align: top; }
th { background: #f5f5f5; } td.num { text-align: right; font-variant-numeric: tabular-nums; }
.ok { color: #1b7f3b; } .fail { color: #b3261e; font-weight: 600; } .na { color: #888; }
code { font-size: 90%; }
"""


def esc(value):
    return html.escape(str(value))


def run_checks(args):
    """{check: [findings]} of every check, as check.py would report them."""
    results = {}
    for name, function in check.CHECKS.items():
        findings = []
        ctx = check.Context(args, findings)
        with contextlib.redirect_stdout(io.StringIO()):  # the checks' summaries
            function(ctx, findings)
        results[name] = findings
    return results


def coverage_by_target(coverage):
    """{unit or program file: {level: measures}}."""
    result = {}
    for data in coverage:
        for level, targets in data["levels"].items():
            for target, measures in targets.items():
                result.setdefault(target, {})[level] = measures
    return result


def add_coverage(need, measured):
    for level, measures in measured.items():
        for kind in ("branches", "functions"):
            need[f"coverage_{level.replace('-', '_')}_{kind}"] = round(check.percent(measures[kind]), 1)


def outcomes(coverage):
    result = {}
    for data in coverage:
        result.update(data["tests"])
    return result


def binary_of(model, code_file):
    name = model["label"].split(":")[-1]
    if code_file["role"] == "component_test":
        return f"{name}.component_test.{Path(code_file['path']).stem}"
    if code_file["role"] in ("unit", "multi_unit_test", "program"):
        return f"{name}.unit_tests"
    return name


def enrich(needs, models, covered, results):
    """Adds the results to the needs: coverage on units and programs, outcomes on tests."""
    for target, measured in covered.items():
        if target in needs:
            add_coverage(needs[target], measured)
    for model in models:
        for code_file in model["files"]:
            if model["kind"] == "component" and code_file["role"] == "program":
                need = needs.get(code_need_id(model, code_file))
                if need is not None:
                    add_coverage(need, covered.get(code_file["path"], {}))
            for test in code_file["tests"]:
                need = needs.get(test_need_id(model, code_file, test))
                if need is not None:
                    key = f"{binary_of(model, code_file)}::{test['name']}"
                    need["outcome"] = results.get(key, "not run")
    return needs


def render(ctx, findings, covered, thresholds):
    out = [
        "<!DOCTYPE html><html><head><meta charset='utf-8'><title>Rust quality report</title>",
        f"<style>{STYLE}</style></head><body>",
    ]
    out.append("<h1>Rust quality report</h1>")
    total = sum(len(f) for f in findings.values())
    out.append(
        f"<p class='{'fail' if total else 'ok'}'>{total} finding(s).</p><table><tr><th>Check</th><th>Result</th></tr>"
    )
    for name, items in findings.items():
        state = f"<span class='fail'>{len(items)} finding(s)</span>" if items else "<span class='ok'>pass</span>"
        out.append(f"<tr><td>{esc(name)}</td><td>{state}</td></tr>")
    out.append("</table>")
    for name, items in findings.items():
        if items:
            out.append(f"<h3>{esc(name)}</h3><ul>" + "".join(f"<li>{esc(i)}</li>" for i in items) + "</ul>")

    for model in ctx.components:
        comp = ctx.needs.get(model["design"], {})
        out.append(f"<h2>{esc(model['design'])} {esc(comp.get('title', ''))}</h2>")
        out.append(
            f"<p>Crate <code>{esc(model['crate'])}</code> ({esc(model['label'])}); satisfies "
            f"{esc(', '.join(comp.get('satisfies', [])) or 'nothing')}.</p>"
        )
        out.append("<table><tr><th>Unit</th><th>Files</th><th>Complexity (max / sum)</th><th>Lines</th>")
        out.extend(f"<th>{level} %<br>branch / fn</th>" for level in check.LEVELS)
        out.append("<th>Failure modes</th></tr>")
        rows = []
        for code_file in model["files"]:
            if code_file["role"] == "program":
                rows.append(
                    ("program", [code_file["path"]], code_file["functions"], code_file["lines"], code_file["path"])
                )
        measures = ctx.unit_measures()
        own = sorted({u for f in ctx.units(model) for u in f["units"]})
        rows = [(u, measures[u]["files"], measures[u]["functions"], measures[u]["lines"], u) for u in own] + rows
        for unit, files, functions, lines, target in rows:
            complexities = [f["complexity"] for f in functions]
            fms = [n["id"] for n in ctx.back(ctx.needs.get(unit, {}), "affects") if n["type"] == "fm"]
            paths = "<br>".join(f"<code>{esc(p)}</code>" for p in files)
            out.append(
                f"<tr><td>{esc(unit)}</td><td>{paths}</td>"
                f"<td class='num'>{max(complexities or [0])} / {sum(complexities)}</td><td class='num'>{lines}</td>"
            )
            for level in check.LEVELS:
                measured = covered.get(target, {}).get(level)
                if measured is None:
                    out.append('<td class="num na">–</td>')
                    continue
                branch, function = check.percent(measured["branches"]), check.percent(measured["functions"])
                css = "fail" if min(branch, function) < thresholds[level] else "ok"
                out.append(f'<td class="num {css}">{branch:.0f} / {function:.0f}</td>')
            out.append(f"<td>{esc(', '.join(fms) or '–')}</td></tr>")
        out.append("</table>")
        threats = {t.get("category"): t for t in ctx.back(comp, "affects") if t["type"] == "threat"}
        out.append("<table><tr><th>Attack vector</th><th>Threat</th><th>Closed by</th></tr>")
        for category in ctx.config["categories"]:
            threat = threats.get(category)
            if threat is None:
                out.append(f"<tr><td>{esc(category)}</td><td class='fail'>not analyzed</td><td></td></tr>")
                continue
            controls = [n["id"] for n in ctx.back(threat, "mitigates") if n["type"] == "ctrl"]
            closed = ", ".join(controls) or (
                f"not applicable: {threat['not_applicable']}" if threat.get("not_applicable") else ""
            )
            css = "" if closed else " class='fail'"
            out.append(
                f"<tr><td>{esc(category)}</td><td>{esc(threat['id'])} {esc(threat.get('title', ''))}</td>"
                f"<td{css}>{esc(closed or 'open')}</td></tr>"
            )
        out.append("</table>")
    out.append("</body></html>\n")
    return "".join(out)


def main(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument("--needs", required=True)
    parser.add_argument("--config", default="")
    parser.add_argument("--model", required=True)
    parser.add_argument("--html", required=True)
    parser.add_argument("--code", nargs="*", default=[])
    parser.add_argument("--coverage", nargs="*", default=[])
    args = parser.parse_args(argv[1:])

    findings = run_checks(SimpleNamespace(**vars(args)))
    ctx = check.Context(args, [])
    covered = coverage_by_target(ctx.coverage)
    data = json.loads(Path(args.needs).read_text(encoding="utf-8"))
    needs = data["versions"][data["current_version"]]["needs"]
    enrich(needs, ctx.models, covered, outcomes(ctx.coverage))
    data["rust_quality"] = {"findings": findings, "limits": ctx.config}
    with open(args.model, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, sort_keys=True)
        f.write("\n")
    with open(args.html, "w", encoding="utf-8") as f:
        f.write(render(ctx, findings, covered, ctx.config["coverage"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
