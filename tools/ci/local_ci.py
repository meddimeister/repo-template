"""Run the GitHub Actions CI locally with act, by default in the background.

The workflow in .github/workflows/ci.yml, and the project's own
.github/workflows/project.yml if there is one, run unchanged in Docker containers,
using the same image tag for every run (pinned by digest below). Each run is
a `push` event whose `before` commit is the last commit that passed local CI
(or the merge base with origin), so the change detection in the workflow
behaves as on GitHub. Uncommitted changes are included: act copies the
working tree. Locally every job is elected (CI_JOBS=all); on GitHub only the
jobs listed in the repository variable CI_JOBS run.

State lives in .ci/ (git-ignored): the log of each run, the result of the
last one and the last commit that passed.

Usage (via `bazel run //:ci -- <command>`):
  run [--foreground] [--all] [--job JOB] [-- ACT_ARGS...]   (default)
  status
  logs
  stop
"""

import argparse
import datetime
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

from python.runfiles import Runfiles

WORKFLOW = ".github/workflows/ci.yml"
# The project's own workflow (optional, owned by the project) runs with it.
PROJECT_WORKFLOW = ".github/workflows/project.yml"
# catthehacker/ubuntu:act-24.04, the usual act image for ubuntu-latest jobs.
IMAGE = "catthehacker/ubuntu@sha256:ff299bad5405fdd19a8246375a7818db4d19d2487b6c91147ec629338aece732"
ZERO_SHA = "0" * 40


class Workspace:
    def __init__(self, root: Path):
        self.root = root
        self.state = root / ".ci"
        self.logs = self.state / "logs"
        self.pid_file = self.state / "run.pid"
        self.result_file = self.state / "result.json"
        self.last_success = self.state / "last-success"
        self.event_file = self.state / "event.json"

    def git(self, *args: str) -> str | None:
        proc = subprocess.run(["git", *args], cwd=self.root, capture_output=True, text=True)
        return proc.stdout.strip() if proc.returncode == 0 else None

    def running_pid(self) -> int | None:
        try:
            pid = int(self.pid_file.read_text())
            os.kill(pid, 0)
            return pid
        except (FileNotFoundError, ValueError, ProcessLookupError, PermissionError):
            return None

    def latest_log(self) -> Path | None:
        logs = sorted(self.logs.glob("*.log")) if self.logs.is_dir() else []
        return logs[-1] if logs else None

    def result(self) -> dict | None:
        try:
            return json.loads(self.result_file.read_text())
        except (FileNotFoundError, json.JSONDecodeError):
            return None

    def base_commit(self, run_all: bool) -> str:
        """The `before` commit: what the workflow diffs against."""
        if run_all:
            return ZERO_SHA
        if self.last_success.exists():
            last = self.last_success.read_text().strip()
            if self.git("merge-base", "--is-ancestor", last, "HEAD") is not None:
                return last
        for ref in ("origin/HEAD", "origin/main", "origin/master"):
            base = self.git("merge-base", "HEAD", ref)
            if base:
                return base
        return ZERO_SHA


def now() -> str:
    return datetime.datetime.now().isoformat(timespec="seconds")


def short(sha: str | None) -> str:
    return (sha or "?")[:12]


def job_lines(log: Path | None) -> list[str]:
    """The per-job outcome lines act prints (e.g. '[CI/build] Job succeeded')."""
    if not log or not log.exists():
        return []
    pattern = re.compile(r"^\[(?P<job>[^\]]+)\].*(?P<outcome>Job succeeded|Job failed)")
    out = []
    for line in log.read_text(errors="replace").splitlines():
        m = pattern.search(line)
        if m:
            out.append(f"  {m.group('job').strip()}: {m.group('outcome')}")
    return out


def check_docker() -> str | None:
    if shutil.which("docker") is None:
        if os.path.exists("/var/run/docker.sock") or os.environ.get("DOCKER_HOST"):
            return None
        return "Docker is not available. act needs a Docker daemon (in the dev container it comes from the docker-outside-of-docker feature)."
    proc = subprocess.run(["docker", "info"], capture_output=True, text=True)
    if proc.returncode != 0:
        return "Docker is not reachable (`docker info` failed). Is the daemon running?"
    return None


def cmd_run(ws: Workspace, act: str, args: argparse.Namespace) -> int:
    if pid := ws.running_pid():
        print(f"Local CI is already running (pid {pid}). See: bazel run //:ci -- status")
        return 1
    if not (ws.root / WORKFLOW).exists():
        print(f"No {WORKFLOW} in this repository.")
        return 1
    if error := check_docker():
        print(error)
        return 1

    head = ws.git("rev-parse", "HEAD") or ZERO_SHA
    branch = ws.git("rev-parse", "--abbrev-ref", "HEAD") or "main"
    base = ws.base_commit(args.all)
    dirty = bool(ws.git("status", "--porcelain"))

    ws.logs.mkdir(parents=True, exist_ok=True)
    ws.event_file.write_text(
        json.dumps(
            {
                "ref": f"refs/heads/{branch}",
                "before": base,
                "after": head,
                "head_commit": {"id": head},
                "repository": {"default_branch": "main"},
            },
            indent=2,
        )
    )
    workflows = WORKFLOW
    if (ws.root / PROJECT_WORKFLOW).exists():
        # act takes one file or directory: stage both workflows together, so
        # other workflow files (e.g. the template's own) do not run.
        staged = ws.state / "workflows"
        shutil.rmtree(staged, ignore_errors=True)
        staged.mkdir(parents=True)
        for name in (WORKFLOW, PROJECT_WORKFLOW):
            shutil.copy(ws.root / name, staged / Path(name).name)
        workflows = str(staged.relative_to(ws.root))
    volume = re.sub(r"[^a-zA-Z0-9_.-]", "-", ws.root.name).strip("-.") or "repo"
    cmd = [
        act,
        "push",
        "--workflows", workflows,
        "--eventpath", str(ws.event_file),
        "--platform", f"ubuntu-latest={IMAGE}",
        "--pull=false",
        "--rm",
        # Elect every job; on GitHub the repository variable decides.
        "--var", "CI_JOBS=all",
        # Shared Bazel caches (see .github/actions/setup-bazel) survive
        # between runs in a Docker volume.
        "--container-options", " ".join([f"--volume {volume}-ci-cache:/root/.cache/ci", *args.container_option]),
    ]
    if args.job:
        cmd += ["--job", args.job]
    cmd += args.act_args

    log = ws.logs / (datetime.datetime.now().strftime("%Y%m%d-%H%M%S") + ".log")
    header = (
        f"Local CI started {now()}\n"
        f"  commit: {short(head)}{' + uncommitted changes' if dirty else ''} on {branch}\n"
        f"  base:   {short(base)}{' (run everything)' if base == ZERO_SHA else ''}\n"
        f"  log:    {log.relative_to(ws.root)}\n"
    )
    print(header, end="")

    if args.foreground:
        return supervise(ws, cmd, log, head, base, header, tee=True)

    pid = os.fork()
    if pid:
        print("Running in the background. Check on it with:\n"
              "  bazel run //:ci -- status\n"
              "  bazel run //:ci -- logs")
        return 0
    # Child: detach from the terminal and from `bazel run`.
    os.setsid()
    devnull = os.open(os.devnull, os.O_RDWR)
    for fd in (0, 1, 2):
        os.dup2(devnull, fd)
    os._exit(supervise(ws, cmd, log, head, base, header, tee=False))


def supervise(ws, cmd, log: Path, head: str, base: str, header: str, tee: bool) -> int:
    ws.pid_file.write_text(str(os.getpid()))
    started = now()
    try:
        with log.open("w") as out:
            out.write(header + "\n")
            out.flush()
            proc = subprocess.Popen(cmd, cwd=ws.root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

            def forward(signum, _frame):
                proc.send_signal(signal.SIGINT)

            signal.signal(signal.SIGTERM, forward)
            signal.signal(signal.SIGINT, forward)
            for line in proc.stdout:
                out.write(line)
                out.flush()
                if tee:
                    sys.stdout.write(line)
            code = proc.wait()
            status = "success" if code == 0 else ("cancelled" if code < 0 or code == 130 else "failure")
            out.write(f"\nLocal CI finished {now()}: {status} (exit {code})\n")
        ws.result_file.write_text(
            json.dumps(
                {"status": status, "exit": code, "commit": head, "base": base,
                 "started": started, "finished": now(), "log": str(log.relative_to(ws.root))},
                indent=2,
            )
        )
        if status == "success":
            ws.last_success.write_text(head + "\n")
        if tee:
            print(f"\nLocal CI {status}.")
        return code
    finally:
        ws.pid_file.unlink(missing_ok=True)


def cmd_status(ws: Workspace) -> int:
    if pid := ws.running_pid():
        log = ws.latest_log()
        started = ws.pid_file.stat().st_mtime  # written once, when the run starts
        print(f"Local CI is running (pid {pid}) for {int(time.time() - started)}s. Log: {log.relative_to(ws.root) if log else '?'}")
        lines = job_lines(log)
        print("Jobs finished so far:" if lines else "No job finished yet.")
        print("\n".join(lines))
        return 0
    result = ws.result()
    if not result:
        print("Local CI has not run yet. Start it with: bazel run //:ci")
        return 0
    print(f"Last local CI run: {result['status'].upper()} for commit {short(result['commit'])}, finished {result['finished']}.")
    lines = job_lines(ws.root / result["log"])
    if lines:
        print("\n".join(lines))
    print(f"Log: {result['log']}")
    return 0 if result["status"] == "success" else 1


def cmd_logs(ws: Workspace) -> int:
    log = ws.latest_log()
    if not log:
        print("No local CI log yet.")
        return 1
    with log.open(errors="replace") as f:
        while True:
            line = f.readline()
            if line:
                sys.stdout.write(line)
                continue
            if not ws.running_pid():
                sys.stdout.write(f.read())
                return 0
            time.sleep(0.5)


def cmd_stop(ws: Workspace) -> int:
    pid = ws.running_pid()
    if not pid:
        print("Local CI is not running.")
        return 0
    os.kill(pid, signal.SIGTERM)
    print(f"Stopping local CI (pid {pid}); act removes its containers.")
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="bazel run //:ci --",
        description=__doc__.split("\n\n")[0],
        epilog="Arguments after a further `--` are passed to act.",
    )
    parser.add_argument("--act", required=True, help=argparse.SUPPRESS)
    parser.add_argument("command", nargs="?", default="run", choices=["run", "status", "logs", "stop"])
    parser.add_argument("--foreground", action="store_true", help="run in this terminal instead of the background")
    parser.add_argument("--all", action="store_true", help="ignore change detection and run every job")
    parser.add_argument("--job", help="run only this job (by id, e.g. build)")
    parser.add_argument("--container-option", action="append", default=[], metavar="OPTION",
                        help="extra `docker run` option for the job containers (repeatable), e.g. a proxy CA mount")
    # Everything after a literal `--` goes to act unchanged.
    act_args = argv[argv.index("--") + 1:] if "--" in argv else []
    args = parser.parse_args(argv[:argv.index("--")] if "--" in argv else argv)
    args.act_args = act_args

    root = os.environ.get("BUILD_WORKSPACE_DIRECTORY")
    if not root:
        print("Run this with `bazel run //:ci`.")
        return 1
    ws = Workspace(Path(root))
    if args.command == "status":
        return cmd_status(ws)
    if args.command == "logs":
        return cmd_logs(ws)
    if args.command == "stop":
        return cmd_stop(ws)
    act = Runfiles.Create().Rlocation(args.act)
    return cmd_run(ws, act, args)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
