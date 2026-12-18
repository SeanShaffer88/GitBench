"""`stage`: add paths to the index."""

from __future__ import annotations

from gitbench.core import ensure_repo, get_status, run_git
from gitbench.errors import GitBenchError


def run(args) -> str:
    repo = ensure_repo(args.repo)
    if args.all:
        run_git(repo, ["add", "-A"])
    elif args.paths:
        run_git(repo, ["add", "--", *args.paths])
    else:
        raise GitBenchError("nothing to stage: give paths or --all")
    st = get_status(repo)
    if not st.staged:
        return "nothing staged"
    return "staged:\n" + "\n".join(f"  {e.path}" for e in st.staged)
