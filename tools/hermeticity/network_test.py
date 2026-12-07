"""Fails when a test can reach the network: proof that actions run sandboxed
without network access (.bazelrc: --sandbox_default_allow_network=false).

On Linux the sandbox gives each action its own network namespace, which has
no routes. Routes mean no network sandbox: typically Bazel fell back to the
processwrapper sandbox because the container does not allow user
namespaces. Elsewhere (macOS) the sandbox denies connecting at all. Nothing
is sent either way.
"""

import errno
import socket
import sys
from pathlib import Path

_HINT = """
Bazel cannot sandbox the network here. Inside a container, Bazel's
linux-sandbox needs user namespaces and an unmasked /proc: run the container
with --security-opt seccomp=unconfined --security-opt systempaths=unconfined
(the dev container does). On a host with AppArmor's
kernel.apparmor_restrict_unprivileged_userns=1 (Ubuntu 24.04), set it to 0
(the GitHub setup action does)."""


def _routes():
    routes = []
    for table, iface_column in (("/proc/net/route", 0), ("/proc/net/ipv6_route", -1)):
        path = Path(table)
        if not path.exists():
            continue
        for line in path.read_text().splitlines():
            fields = line.split()
            if not fields or fields[0] == "Iface":
                continue
            if fields[iface_column] != "lo":
                routes.append(f"{table}: {line.strip()}")
    return routes


def main():
    if sys.platform.startswith("linux"):
        routes = _routes()
        if routes:
            print("The test sandbox has network routes:\n  " + "\n  ".join(routes) + "\n" + _HINT)
            return 1
        print("No network routes in the sandbox.")
        return 0

    # 192.0.2.1 (TEST-NET-1) is reserved for documentation: never answered.
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(2)
        try:
            s.connect(("192.0.2.1", 9))
        except PermissionError:
            print("The sandbox denies network access.")
            return 0
        except OSError as e:
            if e.errno in (errno.EPERM, errno.EACCES):
                print("The sandbox denies network access.")
                return 0
            print(f"Connecting was not denied by the sandbox ({e}).\n{_HINT}")
            return 1
    print("Connecting succeeded: the sandbox allows network access.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
