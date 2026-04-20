import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass
class CommitInfo:
    commit_hash: str
    short_hash: str
    subject: str
    author: str
    files_changed: int
    insertions: int
    deletions: int


@dataclass
class RepoSnapshot:
    repo_name: str
    repo_path: str
    branch: str
    staged_files: int
    unstaged_files: int
    untracked_files: int
    latest_commit: Optional[CommitInfo] = None


class GitInspectionError(RuntimeError):
    pass


def _run_git(repo: Path, *args: str) -> str:
    try:
        result = subprocess.run(
            ["git", "-C", str(repo), *args],
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    except FileNotFoundError as exc:
        raise GitInspectionError("Git is not installed or not on PATH.") from exc
    except subprocess.CalledProcessError as exc:
        stderr = exc.stderr.strip()
        raise GitInspectionError(stderr or "Unable to inspect git repository.") from exc
    return result.stdout.strip()


def inspect_latest_commit(repo_path: str = ".") -> CommitInfo:
    repo = Path(repo_path).resolve()
    if not repo.exists():
        raise GitInspectionError(f"Path does not exist: {repo}")

    _run_git(repo, "rev-parse", "--is-inside-work-tree")
    meta = _run_git(repo, "log", "-1", "--pretty=format:%H%n%h%n%s%n%an")
    parts = meta.splitlines()
    if len(parts) < 4:
        raise GitInspectionError("No commit metadata found.")

    numstat = _run_git(repo, "show", "--numstat", "--format=", "-1", parts[0])
    files_changed = 0
    insertions = 0
    deletions = 0
    for line in numstat.splitlines():
        columns = line.split("\t")
        if len(columns) < 3:
            continue
        files_changed += 1
        add_raw, del_raw = columns[0], columns[1]
        if add_raw.isdigit():
            insertions += int(add_raw)
        if del_raw.isdigit():
            deletions += int(del_raw)

    return CommitInfo(
        commit_hash=parts[0],
        short_hash=parts[1],
        subject=parts[2],
        author=parts[3],
        files_changed=files_changed,
        insertions=insertions,
        deletions=deletions,
    )


def inspect_repo_snapshot(repo_path: str = ".") -> RepoSnapshot:
    repo = Path(repo_path).resolve()
    if not repo.exists():
        raise GitInspectionError(f"Path does not exist: {repo}")

    root = Path(_run_git(repo, "rev-parse", "--show-toplevel")).resolve()
    branch = _run_git(repo, "rev-parse", "--abbrev-ref", "HEAD")
    status_raw = _run_git(repo, "status", "--short")

    staged_files = 0
    unstaged_files = 0
    untracked_files = 0
    for line in status_raw.splitlines():
        if not line:
            continue
        if line.startswith("??"):
            untracked_files += 1
            continue
        staged_flag = line[0]
        unstaged_flag = line[1] if len(line) > 1 else " "
        if staged_flag != " ":
            staged_files += 1
        if unstaged_flag != " ":
            unstaged_files += 1

    latest_commit = None
    try:
        latest_commit = inspect_latest_commit(str(root))
    except GitInspectionError:
        latest_commit = None

    return RepoSnapshot(
        repo_name=root.name,
        repo_path=str(root),
        branch=branch,
        staged_files=staged_files,
        unstaged_files=unstaged_files,
        untracked_files=untracked_files,
        latest_commit=latest_commit,
    )
