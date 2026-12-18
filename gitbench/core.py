"""Shared helpers: one git runner, and porcelain v2 status parsing."""

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from gitbench.errors import GitBenchError

GIT = os.environ.get("GITBENCH_GIT", "git")


def run_git(
    repo: str | Path,
    args: list[str],
    check: bool = True,
) -> subprocess.CompletedProcess[str]:
    """Run one git command in `repo`. All git calls go through here."""
    try:
        proc = subprocess.run(
            [GIT, *args],
            cwd=str(repo),
            capture_output=True,
            text=True,
        )
    except FileNotFoundError:
        raise GitBenchError(f"git binary not found: {GIT}") from None
    except NotADirectoryError:
        raise GitBenchError(f"not a directory: {repo}") from None
    if check and proc.returncode != 0:
        msg = proc.stderr.strip() or proc.stdout.strip() or "git failed"
        raise GitBenchError(msg)
    return proc


def ensure_repo(repo: str | Path) -> Path:
    """Return the repo root path, or raise a plain error."""
    path = Path(repo)
    if not path.is_dir():
        raise GitBenchError(f"not a directory: {path}")
    proc = run_git(path, ["rev-parse", "--git-dir"], check=False)
    if proc.returncode != 0:
        raise GitBenchError(f"not a git repository: {path}")
    return path


def git_out(repo: str | Path, args: list[str]) -> str:
    """Run git and return stdout."""
    return run_git(repo, args).stdout


@dataclass
class FileEntry:
    """One changed file from porcelain v2 output."""

    path: str
    x: str  # staged status code ('.' = unmodified)
    y: str  # worktree status code ('.' = unmodified)
    kind: str  # ordinary | rename | unmerged | untracked


@dataclass
class RepoStatus:
    """Parsed state of one repository."""

    branch: str = ""
    upstream: str | None = None
    ahead: int = 0
    behind: int = 0
    entries: list[FileEntry] = field(default_factory=list)
    stash_count: int = 0

    @property
    def staged(self) -> list[FileEntry]:
        return [e for e in self.entries if e.kind != "untracked" and e.x != "."]

    @property
    def unstaged(self) -> list[FileEntry]:
        return [e for e in self.entries if e.kind != "untracked" and e.y != "."]

    @property
    def untracked(self) -> list[FileEntry]:
        return [e for e in self.entries if e.kind == "untracked"]

    @property
    def conflicts(self) -> list[FileEntry]:
        return [e for e in self.entries if e.kind == "unmerged"]

    @property
    def dirty_count(self) -> int:
        return len(self.entries)


def parse_porcelain_v2(text: str) -> RepoStatus:
    """Parse `git status --porcelain=v2 --branch` output."""
    st = RepoStatus()
    for line in text.splitlines():
        if not line:
            continue
        if line.startswith("# branch.head "):
            st.branch = line[len("# branch.head ") :].strip()
            if st.branch == "(detached from HEAD)":
                st.branch = "HEAD (detached)"
        elif line.startswith("# branch.upstream "):
            st.upstream = line[len("# branch.upstream ") :].strip()
        elif line.startswith("# branch.ab "):
            # Format: +<ahead> -<behind>
            for tok in line[len("# branch.ab ") :].split():
                if tok.startswith("+"):
                    st.ahead = int(tok[1:])
                elif tok.startswith("-"):
                    st.behind = int(tok[1:])
        elif line.startswith("1 "):
            parts = line.split(" ", 8)
            xy, path = parts[1], parts[8]
            st.entries.append(FileEntry(path, xy[0], xy[1], "ordinary"))
        elif line.startswith("2 "):
            parts = line.split(" ", 9)
            xy = parts[1]
            path_field = parts[9]
            path = path_field.split("\t")[0]
            st.entries.append(FileEntry(path, xy[0], xy[1], "rename"))
        elif line.startswith("u "):
            parts = line.split(" ", 10)
            xy, path = parts[1], parts[10]
            st.entries.append(FileEntry(path, xy[0], xy[1], "unmerged"))
        elif line.startswith("? "):
            st.entries.append(FileEntry(line[2:], "?", "?", "untracked"))
        # Ignored lines ("! ") are skipped on purpose.
    return st


def get_status(repo: str | Path) -> RepoStatus:
    """Full status of one repo: parsed porcelain plus stash count."""
    out = git_out(repo, ["status", "--porcelain=v2", "--branch"])
    st = parse_porcelain_v2(out)
    stash = git_out(repo, ["stash", "list"]).strip()
    st.stash_count = len(stash.splitlines()) if stash else 0
    return st
