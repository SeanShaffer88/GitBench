# GitBench

A small, fast, CLI-first Git workbench for the common loop across many local checkouts. It is a purpose-built slice of Git Extensions / GitHub Desktop: see every repo's state at a glance, stage, commit, branch, diff, and sync, without leaving the terminal.

GitBench drives the real `git` binary. It does not reimplement Git, and it has no network code of its own; only `git fetch`, `pull`, and `push` talk to remotes, through git itself.

## Install

```sh
pip install .
```

You need git on your PATH. That is the only requirement.

## Commands

### scan — every repo under a folder

```sh
gitbench scan E:\Repo
gitbench scan ~/workspace --dirty-only
```

Finds repos at the root itself and one level deep. Prints a table: repo name, branch, dirty file count, ahead/behind vs upstream (from local refs, no fetch), and stash count. `--dirty-only` keeps only repos with changes or divergence.

### status — one repo, readable

```sh
gitbench status
gitbench status --repo E:\Repo\DevTools
```

Branch, upstream with ahead/behind, staged / unstaged / untracked / conflicted counts with file lists, and stash count.

### stage

```sh
gitbench stage src/app.py README.md
gitbench stage --all
```

Prints what was staged.

### commit

```sh
gitbench commit -m "Fix the parser edge case"
```

Fails with a plain error when nothing is staged. Prints the new commit's short hash and subject.

### branch

```sh
gitbench branch                  # list, current marked with *
gitbench branch feat/new-thing   # create and switch
gitbench branch --switch main    # switch
gitbench branch --delete old     # safe delete only
```

Delete uses `git branch -d`: git refuses unmerged branches, and GitBench refuses to delete the current branch.

### diff

```sh
gitbench diff
gitbench diff --staged
gitbench diff --stat
```

### log

```sh
gitbench log
gitbench log --n 25
```

One line per commit: short hash, subject, relative date, author.

### sync

```sh
gitbench sync
```

Fetch, then pull `--ff-only` when behind, then push when ahead. On divergence or conflict it stops with a clear error. It never merges or rebases for you.

### conflicts

```sh
gitbench conflicts
```

Lists conflicted files during a merge or rebase, with the conflict type per file (both modified, both added, deleted by us, and so on). Prints `no conflicts` when clean.

## The daily loop

```sh
gitbench scan ~/workspace --dirty-only
cd ~/workspace/SomeRepo
gitbench status
gitbench stage --all
gitbench commit -m "Describe the change"
gitbench sync
```

## Safety rules — what GitBench will never do

- No `git reset --hard`.
- No `git clean`.
- No force push.
- No `git checkout -- .` or any other command that throws away work.
- No automatic merge or rebase. Sync is fast-forward only.
- Branch delete is safe delete only (`-d`, never `-D`).

## Known limits

- `scan` looks one level deep, plus the root itself. Deeper trees are out of scope.
- `sync` is fast-forward only. Diverged branches are reported, not resolved.
- Ahead/behind in `scan` and `status` use local refs. Run `sync` (which fetches) for fresh numbers.

## Design rules

- Small: one job, the common loop.
- Fast: state comes from `git status --porcelain=v2`, one call per repo.
- Scriptable: plain text tables and lists, `--quiet`, non-zero exit codes, errors on stderr.

## License

MIT, copyright Sean Shaffer.
