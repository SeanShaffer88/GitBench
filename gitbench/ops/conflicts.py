"""`conflicts`: list conflicted files and their conflict types."""

from __future__ import annotations

from gitbench.core import ensure_repo, get_status

CONFLICT_TYPES = {
    "DD": "both deleted",
    "AU": "added by us",
    "UD": "deleted by them",
    "UA": "added by them",
    "DU": "deleted by us",
    "AA": "both added",
    "UU": "both modified",
}


def run(args) -> str:
    repo = ensure_repo(args.repo)
    st = get_status(repo)
    if not st.conflicts:
        return "no conflicts"
    lines = []
    for e in st.conflicts:
        code = f"{e.x}{e.y}"
        label = CONFLICT_TYPES.get(code, f"conflict ({code})")
        lines.append(f"{e.path}  {label}")
    return "\n".join(lines)
