"""`log`: compact one-line history."""

from __future__ import annotations

from gitbench.core import ensure_repo, git_out


def run(args) -> str:
    repo = ensure_repo(args.repo)
    out = git_out(
        repo,
        ["log", f"-n{args.n}", "--pretty=format:%h  %s  %cr  %an"],
    )
    return out if out.strip() else "no commits yet"
