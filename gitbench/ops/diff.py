"""`diff`: show unstaged or staged changes."""

from __future__ import annotations

from gitbench.core import ensure_repo, git_out


def run(args) -> str:
    repo = ensure_repo(args.repo)
    cmd = ["diff"]
    if args.staged:
        cmd.append("--staged")
    if args.stat:
        cmd.append("--stat")
    out = git_out(repo, cmd)
    return out.rstrip("\n") if out.strip() else "no changes"
