# Changelog

## [Unreleased]

## [1.0.0] - 2026-12-18

### Added
- `scan` command: one table for every repo under a root (root itself plus one level deep) with branch, dirty file count, ahead/behind vs upstream from local refs, and stash count; `--dirty-only` filters to repos with changes or divergence.
- `status` command: readable state of one repo with files grouped as staged, unstaged, untracked, and conflicted.
- `stage` command: stage named paths or everything with `--all`, then print what was staged.
- `commit` command: commit staged changes with `-m`; a plain error when nothing is staged; prints the new short hash and subject.
- `branch` command: list branches with the current one marked, create and switch, switch, and safe-delete (never the current branch, never forced).
- `diff` command: unstaged or `--staged` diffs, full or `--stat`.
- `log` command: compact one-line history with short hash, subject, relative date, and author.
- `sync` command: fetch, fast-forward-only pull when behind, push when ahead; diverged branches stop with a clear error. GitBench never merges or rebases.
- `conflicts` command: conflicted files with the conflict type per file.
- State parsing uses `git status --porcelain=v2 --branch`, the stable machine format, never human output.
- Safety by design: no reset --hard, no clean, no force push, no discarding checkout, anywhere in the tool.
- Global `--repo` and `--quiet`; plain errors on stderr with non-zero exit codes.

### Changed
-

### Deprecated
-

### Removed
-

### Fixed
-

### Security
-
