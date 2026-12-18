"""`branch`: list, create, switch, and safely delete branches."""

from __future__ import annotations

from gitbench.core import ensure_repo, git_out, run_git
from gitbench.errors import GitBenchError


def _branches(repo) -> tuple[list[str], str]:
    names = [
        line.strip()
        for line in git_out(repo, ["branch", "--format=%(refname:short)"]).splitlines()
        if line.strip()
    ]
    current = git_out(repo, ["branch", "--show-current"]).strip()
    return names, current


def run(args) -> str:
    repo = ensure_repo(args.repo)
    if args.delete:
        _, current = _branches(repo)
        if args.delete == current:
            raise GitBenchError(f"cannot delete the current branch: {args.delete}")
        # Plain `git branch -d` is a safe delete: git refuses unmerged branches.
        run_git(repo, ["branch", "-d", args.delete])
        return f"deleted branch: {args.delete}"
    if args.switch:
        run_git(repo, ["switch", args.switch])
        return f"switched to branch: {args.switch}"
    if args.name:
        run_git(repo, ["switch", "-c", args.name])
        return f"created and switched to branch: {args.name}"
    names, current = _branches(repo)
    if not names:
        return "no branches yet"
    return "\n".join(("* " if n == current else "  ") + n for n in names)
