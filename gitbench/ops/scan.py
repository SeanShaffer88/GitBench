"""`scan`: state of every repo under a root folder, at a glance."""

from __future__ import annotations

from pathlib import Path

from gitbench.core import RepoStatus, ensure_repo, get_status
from gitbench.errors import GitBenchError


def find_repos(root: Path) -> list[Path]:
    """Repos at ROOT itself plus one level deep. Sorted by name."""
    if not root.is_dir():
        raise GitBenchError(f"not a directory: {root}")
    found: list[Path] = []
    if (root / ".git").exists():
        found.append(root)
    for child in sorted(root.iterdir(), key=lambda p: p.name.lower()):
        if child.is_dir() and (child / ".git").exists():
            found.append(child)
    found.sort(key=lambda p: p.name.lower())
    return found


def run(args) -> str:
    root = Path(args.root)
    rows: list[tuple[str, RepoStatus]] = []
    for repo in find_repos(root):
        try:
            ensure_repo(repo)
            st = get_status(repo)
        except GitBenchError:
            continue
        if args.dirty_only and st.dirty_count == 0 and st.ahead == 0 and st.behind == 0:
            continue
        rows.append((repo.name, st))
    if not rows:
        return "no repositories found"
    name_w = max(len("REPO"), *(len(n) for n, _ in rows))
    branch_w = max(len("BRANCH"), *(len(s.branch or "-") for _, s in rows))
    lines = [
        f"{'REPO':<{name_w}}  {'BRANCH':<{branch_w}}  {'DIRTY':>5}  {'AHEAD':>5}  {'BEHIND':>6}  {'STASH':>5}"
    ]
    for name, st in rows:
        lines.append(
            f"{name:<{name_w}}  {(st.branch or '-'):<{branch_w}}  "
            f"{st.dirty_count:>5}  {st.ahead:>5}  {st.behind:>6}  {st.stash_count:>5}"
        )
    return "\n".join(lines)
