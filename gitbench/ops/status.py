"""`status`: readable state of one repository."""

from __future__ import annotations

from gitbench.core import ensure_repo, get_status


def run(args) -> str:
    repo = ensure_repo(args.repo)
    st = get_status(repo)
    lines = [f"branch: {st.branch or '-'}"]
    if st.upstream:
        lines.append(f"upstream: {st.upstream} (ahead {st.ahead}, behind {st.behind})")
    else:
        lines.append("upstream: none")
    lines.append(f"stash: {st.stash_count}")
    groups = [
        ("staged", st.staged),
        ("unstaged", st.unstaged),
        ("untracked", st.untracked),
        ("conflicted", st.conflicts),
    ]
    for label, entries in groups:
        lines.append(f"{label}: {len(entries)}")
        for e in entries:
            lines.append(f"  {e.path}")
    if st.dirty_count == 0:
        lines.append("working tree clean")
    return "\n".join(lines)
