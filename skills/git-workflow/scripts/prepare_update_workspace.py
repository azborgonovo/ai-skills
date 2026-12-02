#!/usr/bin/env python3
"""Pick the working tree in which a branch gets updated with its base branch.

The branch is updated where it is already checked out, when that checkout is clean. When
nothing holds the branch, a sibling worktree is added, so that the main clone keeps its own
branch and its uncommitted work. A dirty checkout, or one with a rebase or merge in progress,
is never touched: the script refuses instead of stashing.

When the branch is only behind origin, it is fast-forwarded. On success, prints
"MODE: main-clone", "MODE: existing-worktree", or "MODE: worktree", then "BASE: origin/<base>".
Next comes "LEASE: <sha of origin/<branch>>" with "AHEAD: <n>" and "BEHIND: <n>", or
"LEASE: none" for a branch that origin lacks. "WORKSPACE_PATH: <path>" is the last line. Only
MODE: worktree is disposable. On a refusal, prints "STOP: <reason>" and exits non-zero.

With --remove <path>, removes that worktree and prints "REMOVED: <path>", but only when it
holds no uncommitted change and no commit that origin lacks. git worktree remove checks only
the first, so a rejected push followed by a plain removal loses the updated branch.

With --project <group/project>, the repository is the clone whose origin URL ends in that
path: the current directory first, then a bounded search of the home folder.

Examples:
  prepare_update_workspace.py
  prepare_update_workspace.py --project acme/platform/my-service --branch feat/login --base main
  prepare_update_workspace.py --repo-root ~/dev/my-service --branch feat/login --base develop
  prepare_update_workspace.py --remove ~/dev/my-service.update-feat-login
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path


def run(*cmd, cwd=None):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)


def git(repo, *args):
    return run("git", "-C", str(repo), *args)


def stop(reason):
    print(f"STOP: {reason}")
    sys.exit(1)


def origin_is(tree, project):
    url = git(tree, "remote", "get-url", "origin").stdout.strip().removesuffix(".git").removesuffix("/")
    return url.endswith((f"/{project}", f":{project}"))


SKIPPED_DIRS = {"Library", "node_modules", "Applications", "Pictures", "Music", "Movies"}


def walk_clones(project, name=None):
    home = Path.home()
    for dirpath, dirnames, _ in os.walk(home):
        here = Path(dirpath)
        if (name is None or here.name == name) and (here / ".git").is_dir() and origin_is(here, project):
            return here
        # A clone can hold other clones, so the walk goes on below one.
        if len(here.relative_to(home).parts) >= 5:
            dirnames[:] = []
        else:
            dirnames[:] = [d for d in dirnames if d not in SKIPPED_DIRS and not d.startswith(".")]
    return None


def find_clone(project):
    project = project.strip("/")
    if origin_is(Path.cwd(), project):
        return Path.cwd()
    # Most clones carry the name of their project, which saves a git call per repository.
    clone = walk_clones(project, project.rsplit("/", 1)[-1]) or walk_clones(project)
    if clone:
        return clone
    stop(f"no clone of {project} under {Path.home()}. Ask the user for the path of one and re-run with --repo-root <path>.")


def main_clone_of(path):
    common = git(path, "rev-parse", "--path-format=absolute", "--git-common-dir")
    if common.returncode != 0:
        stop(f"{path} is not inside a git repository")
    return Path(common.stdout.strip()).parent


def default_base(repo):
    head = git(repo, "symbolic-ref", "--short", "refs/remotes/origin/HEAD")
    if head.returncode == 0:
        return head.stdout.strip().removeprefix("origin/")
    stop("origin/HEAD is not set, so the base branch is unknown. Ask the user for it and re-run with --base <branch>.")


def git_paths(tree, *names):
    args = [arg for name in names for arg in ("--git-path", name)]
    return [Path(line) for line in git(tree, "rev-parse", "--path-format=absolute", *args).stdout.splitlines()]


def rebasing_branch(tree):
    for head_name in git_paths(tree, "rebase-merge/head-name", "rebase-apply/head-name"):
        if head_name.is_file():
            return head_name.read_text().strip().removeprefix("refs/heads/")
    return None


def worktree_holding(repo, branch):
    # A rebase detaches HEAD, so the worktree list no longer names the branch it is rebasing.
    path = None
    for line in git(repo, "worktree", "list", "--porcelain").stdout.splitlines():
        if line.startswith("worktree "):
            path = Path(line[len("worktree "):])
        elif line.strip() == f"branch refs/heads/{branch}":
            return path
        elif line.strip() == "detached" and rebasing_branch(path) == branch:
            return path
    return None


def operation_in_progress(tree):
    markers = ("rebase-merge", "rebase-apply", "MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD")
    for marker, path in zip(markers, git_paths(tree, *markers)):
        if path.exists():
            return marker
    return None


def refuse_if_unsafe(tree, branch):
    in_progress = operation_in_progress(tree)
    if in_progress:
        stop(f"{tree} holds {branch} with an unfinished operation ({in_progress}). Ask the user to finish or abort it.")
    # Untracked files survive a rebase or a merge, so only tracked changes block the update.
    dirty = git(tree, "status", "--porcelain", "--untracked-files=no").stdout.strip()
    if dirty:
        stop(f"{tree} holds {branch} with uncommitted changes:\n{dirty}\nAsk the user to commit or set them aside. Do not stash them yourself.")


def has_unpushed_work(tree):
    return bool(git(tree, "rev-list", "-n1", "HEAD", "--not", "--remotes=origin").stdout.strip())


def remove_if_pushed(repo, path, keep_advice):
    dirty = git(path, "status", "--porcelain").stdout.strip()
    if dirty:
        stop(f"{path} holds uncommitted changes:\n{dirty}\n{keep_advice}")
    if has_unpushed_work(path):
        stop(f"{path} holds commits that origin does not have. {keep_advice}")
    remove = git(repo, "worktree", "remove", str(path))
    if remove.returncode != 0:
        stop(f"removing {path} failed: {remove.stderr.strip()}")


def own_worktree_path(repo, branch):
    return repo.parent / f"{repo.name}.update-{branch.replace('/', '-')}"


def add_worktree(repo, branch):
    path = own_worktree_path(repo, branch)
    if path.is_dir():
        remove_if_pushed(repo, path, "It is a leftover worktree. Do not delete it. Ask the user how to proceed.")

    if git(repo, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}").returncode == 0:
        add = git(repo, "worktree", "add", str(path), branch)
    elif git(repo, "rev-parse", "--verify", "--quiet", f"refs/remotes/origin/{branch}").returncode == 0:
        add = git(repo, "worktree", "add", "--track", "-b", branch, str(path), f"origin/{branch}")
    else:
        stop(f"no local or remote branch named {branch}")
    if add.returncode != 0:
        stop(f"adding a worktree for {branch} failed: {add.stderr.strip()}")
    return path


def remove_worktree(path):
    path = Path(path).expanduser().resolve()
    repo = main_clone_of(path)
    if path == repo.resolve():
        stop(f"{path} is the main clone, not a worktree. Leave it in place.")
    remove_if_pushed(repo, path, "Keep the worktree and tell the user its path.")
    print(f"REMOVED: {path}")

def print_remote_state(tree, branch):
    remote = f"origin/{branch}"
    lease = git(tree, "rev-parse", "--verify", "--quiet", f"refs/remotes/{remote}").stdout.strip()
    if not lease:
        print("LEASE: none")
        return
    counts = git(tree, "rev-list", "--left-right", "--count", f"HEAD...{remote}").stdout.split()
    ahead, behind = int(counts[0]), int(counts[1])
    if ahead == 0 and behind > 0:
        ff = git(tree, "merge", "--ff-only", remote)
        if ff.returncode != 0:
            stop(f"fast-forwarding {branch} to {remote} failed: {ff.stderr.strip()}")
        behind = 0
    print(f"LEASE: {lease}")
    print(f"AHEAD: {ahead}")
    print(f"BEHIND: {behind}")


def main():
    ap = argparse.ArgumentParser(description="Pick the working tree in which a branch gets updated with its base.")
    ap.add_argument("--repo-root", default=".", help="Any path inside the repository (default: the current directory)")
    ap.add_argument("--project", help="Code host path of the repository, such as acme/my-service, to find its clone")
    ap.add_argument("--branch", help="Branch to update (default: the branch checked out at --repo-root)")
    ap.add_argument("--base", help="Base branch on origin (default: origin/HEAD)")
    ap.add_argument("--remove", metavar="PATH", help="Remove this worktree once its branch is fully pushed, then exit")
    args = ap.parse_args()
    if args.remove:
        remove_worktree(args.remove)
        return

    start = find_clone(args.project) if args.project else Path(args.repo_root).expanduser().resolve()
    repo = main_clone_of(start)
    branch = args.branch or git(start, "branch", "--show-current").stdout.strip() or rebasing_branch(start)
    if not branch:
        stop(f"{start} has a detached HEAD. Ask the user which branch to update and re-run with --branch <branch>.")
    base = args.base or default_base(repo)
    if branch == base:
        stop(f"{branch} is the base branch itself. Ask the user which branch to update.")

    # A branch that was never pushed has no remote ref, which fails the combined fetch.
    if git(repo, "fetch", "origin", base, branch).returncode != 0:
        fetch = git(repo, "fetch", "origin", base)
        if fetch.returncode != 0:
            stop(f"fetching {base} failed: {fetch.stderr.strip()}")
    git(repo, "worktree", "prune")

    holder = worktree_holding(repo, branch)
    if holder:
        refuse_if_unsafe(holder, branch)
        if holder.resolve() == repo.resolve():
            mode = "main-clone"
        elif holder.resolve() == own_worktree_path(repo, branch).resolve():
            mode = "worktree"
        else:
            mode = "existing-worktree"
    else:
        holder, mode = add_worktree(repo, branch), "worktree"

    print(f"MODE: {mode}")
    print(f"BASE: origin/{base}")
    print_remote_state(holder, branch)
    print(f"WORKSPACE_PATH: {holder}")



if __name__ == "__main__":
    main()
