"""`commit`: commit staged changes."""

from __future__ import annotations

from gitbench.core import ensure_repo, get_status, git_out, run_git
from gitbench.errors import GitBenchError


def run(args) -> str:
    repo = ensure_repo(args.repo)
    st = get_status(repo)
    if not st.staged:
        raise GitBenchError("nothing staged to commit")
    run_git(repo, ["commit", "-m", args.message])
    line = git_out(repo, ["log", "-1", "--format=%h %s"]).strip()
    return f"committed: {line}"
