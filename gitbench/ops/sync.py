"""`sync`: fetch, fast-forward pull, push. Never merges or rebases."""

from __future__ import annotations

from gitbench.core import ensure_repo, get_status, run_git
from gitbench.errors import GitBenchError


def run(args) -> str:
    repo = ensure_repo(args.repo)
    run_git(repo, ["fetch"])
    st = get_status(repo)
    if not st.upstream:
        raise GitBenchError(f"branch {st.branch or '?'} has no upstream; nothing to sync")
    if st.ahead and st.behind:
        raise GitBenchError(
            f"diverged: ahead {st.ahead}, behind {st.behind}. "
            "GitBench will not merge or rebase; resolve it by hand."
        )
    pulled = pushed = 0
    if st.behind:
        proc = run_git(repo, ["pull", "--ff-only"], check=False)
        if proc.returncode != 0:
            msg = proc.stderr.strip() or proc.stdout.strip()
            raise GitBenchError(f"pull --ff-only failed: {msg}")
        pulled = st.behind
    if st.ahead:
        proc = run_git(repo, ["push"], check=False)
        if proc.returncode != 0:
            msg = proc.stderr.strip() or proc.stdout.strip()
            raise GitBenchError(f"push failed: {msg}")
        pushed = st.ahead
    if pulled or pushed:
        parts = []
        if pulled:
            parts.append(f"pulled {pulled}")
        if pushed:
            parts.append(f"pushed {pushed}")
        return f"synced: {', '.join(parts)}"
    return "synced: already up to date"
