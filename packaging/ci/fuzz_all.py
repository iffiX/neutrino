"""Run every Go fuzz target for a time budget, or one target by name.

    python3 packaging/ci/fuzz_all.py
    python3 packaging/ci/fuzz_all.py --total-s 300
    python3 packaging/ci/fuzz_all.py --each-s 10
    python3 packaging/ci/fuzz_all.py --target FuzzParse --each-s 180

Runs on: any machine with the pinned Go on the path. The targets are the
``func Fuzz...`` of the test files in the Go modules below; each runs alone
with ``go test -run '^$' -fuzz '^<name>$'`` in its package, for its share of
the total, or for ``--each-s`` seconds. A crashing input is written by Go
under the package's ``testdata/fuzz/<name>/`` and fails the run. The review
page's rules are in skills/core-code-author/design/security/review.md,
"Fuzz targets".

Not pure: compiles and runs the targets, and Go writes a crashing input.
"""

import argparse
import re
import subprocess
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
# The Go modules whose test files hold fuzz targets.
FUZZ_MODULES = (
    "transport",
    "agent/sshserver",
    "client/android/engine",
    "third_party/cliproxyapi",
)
FUZZ_TARGET = re.compile(r"^func (Fuzz\w+)\(f \*testing\.F\)", re.MULTILINE)
# The release's run: every target, five minutes for all of them together.
FUZZ_TOTAL_S = 300
# A target's least share of a total, the time Go takes to start its workers.
FUZZ_EACH_MIN_S = 5


def main() -> int:
    """Run the targets asked for and report each.

    Returns:
        The process exit status: 0 when every target ran without a crashing
        input.

    Raises:
        SystemExit: When the name given matches no target.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--total-s",
        type=int,
        default=FUZZ_TOTAL_S,
        help="seconds for every target together",
    )
    parser.add_argument("--each-s", type=int, default=0, help="seconds for each target")
    parser.add_argument("--target", default="", help="run this target alone")
    arguments = parser.parse_args()
    targets = find_targets(REPO_ROOT)
    if arguments.target:
        targets = [found for found in targets if found[2] == arguments.target]
        if not targets:
            raise SystemExit(f"no fuzz target {arguments.target}")
    each_s = arguments.each_s or max(FUZZ_EACH_MIN_S, arguments.total_s // len(targets))
    failed = []
    for module, package, name in targets:
        started = time.monotonic()
        ran = subprocess.run(
            [
                "go",
                "test",
                "-run",
                "^$",
                "-fuzz",
                f"^{name}$",
                "-fuzztime",
                f"{each_s}s",
                f"./{package}",
            ],
            cwd=REPO_ROOT / module,
            capture_output=True,
            text=True,
            check=False,
        )
        elapsed = time.monotonic() - started
        verdict = "ok" if ran.returncode == 0 else "FAILED"
        print(f"{verdict} {module}/{package} {name} {elapsed:.0f}s", flush=True)
        if ran.returncode != 0:
            print(ran.stdout + ran.stderr, flush=True)
            failed.append(name)
    print(f"{len(targets) - len(failed)} of {len(targets)} targets passed")
    return 1 if failed else 0


def find_targets(root: Path) -> list:
    """Every fuzz target of the modules, in a stable order.

    Args:
        root: The repository's root.

    Returns:
        ``(module, package, name)`` for each target, the package relative to
        its module, ``.`` for the module's own.
    """
    targets = []
    for module in FUZZ_MODULES:
        module_dir = root / module
        for test_file in sorted(module_dir.rglob("*_test.go")):
            package = test_file.parent.relative_to(module_dir).as_posix()
            for name in FUZZ_TARGET.findall(test_file.read_text(encoding="utf-8")):
                targets.append((module, package, name))
    return targets


if __name__ == "__main__":
    sys.exit(main())
