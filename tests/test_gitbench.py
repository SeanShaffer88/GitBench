"""GitBench tests: real git in throwaway tmp_path repos."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="git not installed")

from gitbench import cli  # noqa: E402
from gitbench.core import get_status, parse_porcelain_v2  # noqa: E402


def git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(
        ["git", *args], cwd=str(repo), capture_output=True, text=True
    )
    if check and proc.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {proc.stderr}")
    return proc


def configure(repo: Path) -> None:
    git(repo, "config", "user.email", "test@example.com")
    git(repo, "config", "user.name", "Test User")
    git(repo, "config", "commit.gpgsign", "false")


def make_repo(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    git(path, "init", "-b", "main")
    configure(path)
    (path / "a.txt").write_text("one\n")
    git(path, "add", "-A")
    git(path, "commit", "-m", "first commit")
    return path


# ---------- parser ----------

def test_parse_porcelain_v2():
    text = (
        "# branch.oid abc\n"
        "# branch.head main\n"
        "# branch.upstream origin/main\n"
        "# branch.ab +2 -1\n"
        "1 M. N... 100644 100644 100644 aaa bbb staged.txt\n"
        "1 .M N... 100644 100644 100644 aaa bbb dirty.txt\n"
        "? new.txt\n"
    )
    st = parse_porcelain_v2(text)
    assert st.branch == "main"
    assert st.upstream == "origin/main"
    assert st.ahead == 2 and st.behind == 1
    assert [e.path for e in st.staged] == ["staged.txt"]
    assert [e.path for e in st.unstaged] == ["dirty.txt"]
    assert [e.path for e in st.untracked] == ["new.txt"]
    assert st.dirty_count == 3


# ---------- status / stage / commit ----------

def test_status_counts(tmp_path):
    repo = make_repo(tmp_path / "r")
    (repo / "a.txt").write_text("one\ntwo\n")          # unstaged change
    (repo / "b.txt").write_text("staged\n")
    git(repo, "add", "b.txt")                            # staged
    (repo / "c.txt").write_text("untracked\n")           # untracked
    st = get_status(repo)
    assert st.branch == "main"
    assert [e.path for e in st.staged] == ["b.txt"]
    assert [e.path for e in st.unstaged] == ["a.txt"]
    assert [e.path for e in st.untracked] == ["c.txt"]
    assert st.dirty_count == 3


def test_status_stash_count(tmp_path):
    repo = make_repo(tmp_path / "r")
    (repo / "a.txt").write_text("changed\n")
    git(repo, "stash", "push", "-m", "wip")
    st = get_status(repo)
    assert st.stash_count == 1
    assert st.dirty_count == 0


def test_stage_and_commit_flow(tmp_path, capsys):
    repo = make_repo(tmp_path / "r")
    (repo / "new.txt").write_text("hello\n")
    assert cli.main(["stage", "--repo", str(repo), "new.txt"]) == 0
    out = capsys.readouterr().out
    assert "new.txt" in out
    assert cli.main(["commit", "--repo", str(repo), "-m", "add new file"]) == 0
    out = capsys.readouterr().out
    assert "add new file" in out
    assert get_status(repo).dirty_count == 0


def test_commit_nothing_staged_fails(tmp_path, capsys):
    repo = make_repo(tmp_path / "r")
    assert cli.main(["commit", "--repo", str(repo), "-m", "nope"]) == 1
    assert "nothing staged" in capsys.readouterr().err


def test_stage_all(tmp_path, capsys):
    repo = make_repo(tmp_path / "r")
    (repo / "a.txt").write_text("changed\n")
    (repo / "z.txt").write_text("new\n")
    assert cli.main(["stage", "--repo", str(repo), "--all"]) == 0
    out = capsys.readouterr().out
    assert "a.txt" in out and "z.txt" in out


# ---------- branch ----------

def test_branch_create_switch_delete(tmp_path, capsys):
    repo = make_repo(tmp_path / "r")
    assert cli.main(["branch", "--repo", str(repo), "feat"]) == 0
    capsys.readouterr()
    assert git(repo, "branch", "--show-current").stdout.strip() == "feat"
    assert cli.main(["branch", "--repo", str(repo)]) == 0
    out = capsys.readouterr().out
    assert "* feat" in out and "main" in out
    assert cli.main(["branch", "--repo", str(repo), "--switch", "main"]) == 0
    capsys.readouterr()
    assert cli.main(["branch", "--repo", str(repo), "--delete", "feat"]) == 0
    assert "feat" not in git(repo, "branch", "--format=%(refname:short)").stdout


def test_branch_delete_current_fails(tmp_path, capsys):
    repo = make_repo(tmp_path / "r")
    assert cli.main(["branch", "--repo", str(repo), "--delete", "main"]) == 1
    assert "current branch" in capsys.readouterr().err


def test_branch_delete_unmerged_fails(tmp_path):
    repo = make_repo(tmp_path / "r")
    git(repo, "switch", "-c", "wip")
    (repo / "a.txt").write_text("wip\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-m", "wip commit")
    git(repo, "switch", "main")
    assert cli.main(["branch", "--repo", str(repo), "--delete", "wip"]) == 1


# ---------- diff / log ----------

def test_diff_stat(tmp_path, capsys):
    repo = make_repo(tmp_path / "r")
    (repo / "a.txt").write_text("one\ntwo\nthree\n")
    assert cli.main(["diff", "--repo", str(repo), "--stat"]) == 0
    out = capsys.readouterr().out
    assert "a.txt" in out


def test_diff_staged(tmp_path, capsys):
    repo = make_repo(tmp_path / "r")
    (repo / "a.txt").write_text("changed\n")
    git(repo, "add", "a.txt")
    assert cli.main(["diff", "--repo", str(repo), "--staged"]) == 0
    out = capsys.readouterr().out
    assert "+changed" in out


def test_log(tmp_path, capsys):
    repo = make_repo(tmp_path / "r")
    (repo / "a.txt").write_text("two\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-m", "second commit")
    assert cli.main(["log", "--repo", str(repo)]) == 0
    out = capsys.readouterr().out
    assert "second commit" in out and "first commit" in out
    assert "Test User" in out


# ---------- scan ----------

def test_scan_and_dirty_only(tmp_path, capsys):
    root = tmp_path / "root"
    root.mkdir()
    make_repo(root / "clean-repo")
    dirty = make_repo(root / "dirty-repo")
    (dirty / "loose.txt").write_text("x\n")
    (root / "not-a-repo").mkdir()

    assert cli.main(["scan", str(root)]) == 0
    out = capsys.readouterr().out
    assert "clean-repo" in out and "dirty-repo" in out and "not-a-repo" not in out

    assert cli.main(["scan", str(root), "--dirty-only"]) == 0
    out = capsys.readouterr().out
    assert "dirty-repo" in out and "clean-repo" not in out


def test_scan_root_itself(tmp_path, capsys):
    repo = make_repo(tmp_path / "selfrepo")
    assert cli.main(["scan", str(repo)]) == 0
    out = capsys.readouterr().out
    assert "selfrepo" in out


# ---------- remotes: ahead/behind and sync ----------

def make_remote_pair(tmp_path: Path) -> tuple[Path, Path, Path]:
    """A bare remote plus two clones, a and b."""
    remote = tmp_path / "remote.git"
    git(tmp_path, "init", "--bare", "-b", "main", str(remote))
    seed = make_repo(tmp_path / "seed")
    git(seed, "remote", "add", "origin", str(remote))
    git(seed, "push", "-u", "origin", "main")
    clones = []
    for name in ("a", "b"):
        clone = tmp_path / name
        proc = subprocess.run(
            ["git", "clone", str(remote), str(clone)],
            capture_output=True, text=True,
        )
        assert proc.returncode == 0, proc.stderr
        configure(clone)
        clones.append(clone)
    return remote, clones[0], clones[1]


def test_ahead_behind_from_refs(tmp_path):
    _, a, b = make_remote_pair(tmp_path)
    (a / "a.txt").write_text("from a\n")
    git(a, "add", "-A")
    git(a, "commit", "-m", "a change")
    git(a, "push")
    git(b, "fetch")
    st = get_status(b)
    assert st.behind == 1 and st.ahead == 0
    (b / "b.txt").write_text("from b\n")
    git(b, "add", "-A")
    git(b, "commit", "-m", "b change")
    st = get_status(b)
    assert st.ahead == 1 and st.behind == 1


def test_sync_pull_then_push(tmp_path, capsys):
    remote, a, b = make_remote_pair(tmp_path)
    (a / "a.txt").write_text("from a\n")
    git(a, "add", "-A")
    git(a, "commit", "-m", "a change")
    git(a, "push")

    # b is behind: sync pulls fast-forward.
    assert cli.main(["sync", "--repo", str(b)]) == 0
    out = capsys.readouterr().out
    assert "pulled 1" in out
    assert (b / "a.txt").read_text() == "from a\n"

    # b commits: sync pushes.
    (b / "b.txt").write_text("from b\n")
    git(b, "add", "-A")
    git(b, "commit", "-m", "b change")
    assert cli.main(["sync", "--repo", str(b)]) == 0
    out = capsys.readouterr().out
    assert "pushed 1" in out
    remote_head = git(remote, "log", "-1", "--format=%s", "main").stdout.strip()
    assert remote_head == "b change"

    # Nothing to do.
    assert cli.main(["sync", "--repo", str(b)]) == 0
    assert "up to date" in capsys.readouterr().out


def test_sync_diverged_fails(tmp_path, capsys):
    _, a, b = make_remote_pair(tmp_path)
    (a / "a.txt").write_text("from a\n")
    git(a, "add", "-A")
    git(a, "commit", "-m", "a change")
    git(a, "push")
    (b / "b.txt").write_text("from b\n")
    git(b, "add", "-A")
    git(b, "commit", "-m", "b change")
    assert cli.main(["sync", "--repo", str(b)]) == 1
    assert "diverged" in capsys.readouterr().err


# ---------- conflicts ----------

def test_conflicts_listing(tmp_path, capsys):
    repo = make_repo(tmp_path / "r")
    git(repo, "switch", "-c", "side")
    (repo / "a.txt").write_text("side\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-m", "side change")
    git(repo, "switch", "main")
    (repo / "a.txt").write_text("main\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-m", "main change")
    proc = git(repo, "merge", "side", check=False)
    assert proc.returncode != 0

    st = get_status(repo)
    assert [e.path for e in st.conflicts] == ["a.txt"]

    assert cli.main(["conflicts", "--repo", str(repo)]) == 0
    out = capsys.readouterr().out
    assert "a.txt" in out and "both modified" in out


def test_conflicts_clean(tmp_path, capsys):
    repo = make_repo(tmp_path / "r")
    assert cli.main(["conflicts", "--repo", str(repo)]) == 0
    assert "no conflicts" in capsys.readouterr().out


# ---------- misc ----------

def test_not_a_repo_fails(tmp_path, capsys):
    plain = tmp_path / "plain"
    plain.mkdir()
    assert cli.main(["status", "--repo", str(plain)]) == 1
    assert "not a git repository" in capsys.readouterr().err


def test_quiet(tmp_path, capsys):
    repo = make_repo(tmp_path / "r")
    assert cli.main(["status", "--repo", str(repo), "--quiet"]) == 0
    assert capsys.readouterr().out == ""


def test_python_m_gitbench(tmp_path):
    repo = make_repo(tmp_path / "r")
    proc = subprocess.run(
        ["python3", "-m", "gitbench", "status", "--repo", str(repo)],
        capture_output=True, text=True,
        cwd=str(Path(__file__).resolve().parent.parent),
    )
    assert proc.returncode == 0, proc.stderr
    assert "branch: main" in proc.stdout
