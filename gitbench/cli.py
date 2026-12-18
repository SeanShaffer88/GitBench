"""GitBench command line: argparse wiring for the ops modules."""

from __future__ import annotations

import argparse
import sys

from gitbench.errors import GitBenchError
from gitbench.ops import (
    branch,
    commit,
    conflicts,
    diff,
    log,
    scan,
    stage,
    status,
    sync,
)


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--repo", default=argparse.SUPPRESS,
                        help="repository path (default: current directory)")
    common.add_argument("--quiet", action="store_true", default=argparse.SUPPRESS,
                        help="print nothing on success")

    parser = argparse.ArgumentParser(
        prog="gitbench",
        description="Small, fast Git workbench for the common loop.",
    )
    parser.add_argument("--repo", default=argparse.SUPPRESS,
                        help="repository path (default: current directory)")
    parser.add_argument("--quiet", action="store_true", default=argparse.SUPPRESS,
                        help="print nothing on success")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("scan", parents=[common], help="state of every repo under a root")
    p.add_argument("root", help="folder to scan")
    p.add_argument("--dirty-only", action="store_true",
                   help="only repos with changes or divergence")
    p.set_defaults(handler=scan.run)

    p = sub.add_parser("status", parents=[common], help="readable state of one repo")
    p.set_defaults(handler=status.run)

    p = sub.add_parser("stage", parents=[common], help="stage paths")
    p.add_argument("paths", nargs="*", help="paths to stage")
    p.add_argument("--all", action="store_true", help="stage everything")
    p.set_defaults(handler=stage.run)

    p = sub.add_parser("commit", parents=[common], help="commit staged changes")
    p.add_argument("-m", "--message", required=True, help="commit message")
    p.set_defaults(handler=commit.run)

    p = sub.add_parser("branch", parents=[common], help="list, create, switch, delete branches")
    p.add_argument("name", nargs="?", help="create and switch to this branch")
    p.add_argument("--switch", metavar="NAME", help="switch to an existing branch")
    p.add_argument("--delete", metavar="NAME", help="safely delete a branch")
    p.set_defaults(handler=branch.run)

    p = sub.add_parser("diff", parents=[common], help="show changes")
    p.add_argument("--staged", action="store_true", help="staged changes instead of unstaged")
    p.add_argument("--stat", action="store_true", help="summary instead of full diff")
    p.set_defaults(handler=diff.run)

    p = sub.add_parser("log", parents=[common], help="compact history")
    p.add_argument("--n", type=int, default=10, help="number of commits (default 10)")
    p.set_defaults(handler=log.run)

    p = sub.add_parser("sync", parents=[common], help="fetch, fast-forward pull, push")
    p.set_defaults(handler=sync.run)

    p = sub.add_parser("conflicts", parents=[common], help="list conflicted files")
    p.set_defaults(handler=conflicts.run)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not hasattr(args, "repo"):
        args.repo = "."
    quiet = getattr(args, "quiet", False)
    try:
        result = args.handler(args)
    except GitBenchError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if result and not quiet:
        print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
