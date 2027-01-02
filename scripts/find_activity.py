"""Find dated Git commits locally. No fetch, push, checkout or history edits."""
import argparse
import datetime as dt
import os
import subprocess
from pathlib import Path


def repositories(root, errors):
    for folder, dirs, files in os.walk(root, onerror=errors.append):
        if ".git" in dirs or ".git" in files:
            yield Path(folder)
        dirs[:] = [name for name in dirs if name not in
                   {".git", "node_modules", ".venv", "__pycache__"}
                   and not getattr(os.path, "isjunction", lambda p: False)(os.path.join(folder, name))]


def git(repo, *args):
    return subprocess.run(["git", "--no-pager", "--no-replace-objects", "-C", str(repo), *args],
                          capture_output=True, text=True, encoding="utf-8", errors="replace",
                          check=True, timeout=90).stdout


def matches(repo, day):
    # Git's --since filters committer dates and misses rebased work.
    rows = git(repo, "log", "--all", "--reflog", "--no-show-signature", "--format=%H %aI %cI")
    seen = set()
    for row in rows.splitlines():
        sha, author, committer = row.split()
        if sha in seen:
            continue
        seen.add(sha)
        stamps = [dt.datetime.fromisoformat(s) for s in (author, committer)]
        if not any(day in (s.date(), s.astimezone(dt.timezone.utc).date()) for s in stamps):
            continue
        remote = git(repo, "for-each-ref", "--contains", sha, "--format=%(refname)", "refs/remotes")
        local = git(repo, "for-each-ref", "--contains", sha, "--format=%(refname)", "refs/heads")
        status = "remote-tracked" if remote else "local-branch" if local else "other-ref-or-reflog"
        yield sha, author, committer, status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("day", type=dt.date.fromisoformat)
    parser.add_argument("root", type=Path, nargs="?", default=Path.home())
    args = parser.parse_args()
    if not args.root.is_dir():
        parser.error("Choose an existing directory")
    errors = []
    total = found = 0
    for repo in repositories(args.root, errors):
        total += 1
        try:
            for sha, author, committer, status in matches(repo, args.day):
                found += 1
                print(f"{repo.name!r} {sha} {status} author={author} committer={committer}")
        except (OSError, subprocess.SubprocessError, ValueError) as exc:
            errors.append(exc)
            print(f"Could not inspect {repo.name!r} ({type(exc).__name__})")
    print(f"Repositories: {total}, matches: {found}, errors: {len(errors)}")
    print("Remote tracking uses cached refs. Verify ownership and remote history before pushing.")
    return 1 if errors or not total else 0


if __name__ == "__main__":
    raise SystemExit(main())
