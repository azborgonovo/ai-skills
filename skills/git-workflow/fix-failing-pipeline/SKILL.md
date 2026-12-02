---
name: fix-failing-pipeline
description: >
  Fixes the failed CI pipeline of a GitLab MR or a GitHub PR. It reads the log of each failed job,
  makes sure that the change itself caused the failure, reproduces the failure locally, and commits
  the smallest fix. It pushes on its own only when the commands of every failed job pass locally.
  It stops with a report, and changes nothing, when the base branch fails the same way, when the
  failure comes from the CI infrastructure, or when it cannot reproduce the failure. Use when the
  user asks to fix a red, failed, or broken pipeline, build, CI run, or check on an MR or a PR, or
  pastes the link of a failed job. Use it also when a workflow hands over an MR or PR link whose
  latest pipeline failed.
argument-hint: "<MR/PR link | failed job link>"
---

# Fix Pipeline

A "change" is a GitLab merge request or a GitHub pull request. This skill fixes only a failure that the change caused. A failure that the base branch shares needs a fix on the base branch. A fix inside the change hides it from everyone else.

Keep every log and test output short, because each printed line stays in context. Read the end of a log with `tail`, and search it with `grep`.

## Step 1: Read the change and its failed jobs

On GitLab, a job link `…/-/jobs/<id>` gives the change through the job ref `refs/merge-requests/<iid>/head`. Read the job first with `glab api "projects/<url-encoded project>/jobs/<id>"`.

Read the source branch, the target branch, and the latest pipeline:

```bash
glab api "projects/<url-encoded project>/merge_requests/<iid>"
gh pr view <url> --json headRefName,baseRefName,headRefOid,statusCheckRollup
```

On GitLab, the pipeline is `head_pipeline`. If its status is not `failed`, report the status and stop. List its failed jobs, and keep the jobs with `allow_failure: false`:

```bash
glab api "projects/<url-encoded project>/pipelines/<pipeline id>/jobs?scope[]=failed&per_page=100"
```

On GitHub, the failed checks are the `statusCheckRollup` entries with the conclusion `FAILURE`. The run id is in the link of each check.

## Step 2: Sort out the infrastructure failures

On GitLab, a `failure_reason` other than `script_failure` means a failure outside the code. Examples are `runner_system_failure` and `stuck_or_timeout_failure`. On GitHub, a canceled run or a log that ends before any step of the job ran is the same case.

Do not retry such a job, because a retry costs CI minutes and the user decides on it. If no failed job is left after this step, report the jobs and their reasons, and stop.

## Step 3: Read the logs

```bash
glab api "projects/<url-encoded project>/jobs/<job id>/trace" | tail -n 150
gh run view <run id> --log-failed | tail -n 150
```

Find the first error, not the last line. Note the command of the job that failed. On GitLab, it is in `.gitlab-ci.yml` or in a template that the file includes.

## Step 4: Make sure that the change caused the failure

Read the latest finished pipeline of the target branch, and the files that the change touches:

```bash
glab api "projects/<url-encoded project>/pipelines?ref=<target>&scope=finished&per_page=1"
gh run list --branch <base> --workflow <workflow name> --limit 1 --json conclusion,databaseId
git -C <clone> diff --name-only origin/<target>...origin/<source>
```

The change did not cause the failure in these cases:

- The latest pipeline of the target branch fails a job with the same name and the same error.
- The error points to code or to a dependency that the change does not touch. One example is a new CVE in a package that the change did not add or upgrade.

In those cases, stop and change nothing. Report the job, the error, the evidence, and the fix that the target branch needs.

## Step 5: Prepare the workspace

```bash
PLUGIN_ROOT="${CLAUDE_PLUGIN_ROOT:-$(dirname "$(dirname "$(readlink -f "<skill_dir>/SKILL.md")")")}"
python3 "$PLUGIN_ROOT/scripts/prepare_update_workspace.py" --project <project path> --branch <source> --base <target>
```

`<project path>` is the path of the repository on the code host, such as `acme/platform/my-service`. The helper finds the local clone and fetches. It prints `MODE:`, `LEASE:`, `AHEAD:`, `BEHIND:`, and `WORKSPACE_PATH:`. Run every later command in that path. On `STOP: <reason>`, show the reason and stop. **Never** stash, reset, or discard work to get past a refusal.

If `AHEAD:` is above zero, the local branch holds commits that the pipeline did not test. Stop and ask.

A new worktree has no installed dependencies. If `MODE:` is `worktree`, install them with the lockfile command of the repository.

## Step 6: Reproduce the failure

Run the command of each failed job locally. A smaller part that fails the same way is enough, such as one test project or one test name. Take the command from the CI file and the repository docs.

If the command passes locally, the failure is flaky or depends on the CI environment. Stop and report what you ran and the result. Do not change code that you cannot prove wrong.

If the job needs a service or a secret that only CI has, stop and report it.

## Step 7: Fix and verify

Make the smallest change that fixes the error, and keep the intent of the change. Fix the code. If a test contradicts the behavior that the change asks for, change the test instead. **Never** disable a test, skip a check, or lower a threshold to turn the pipeline green. **Never** add an ignore entry for a security finding.

Commit each fix on its own. Then run the command of every failed job again, plus the tests of the projects that the fix touched.

## Step 8: Push and report

If every command from Step 7 passed, push without asking:

```bash
git -C <workspace_path> push origin <source>
```

If a command failed, report the reason and the exact push command, then ask. If git rejects the push, stop and report what git said. **Never** force-push.

Then report each failed job with its cause, and each commit with its short SHA. Add the local results and the link of the change. Say that the new pipeline is still running.

## Step 9: Clean up

For `MODE: worktree` only, remove the worktree with the helper. **Never** use `git worktree remove`, because it removes a clean worktree with unpushed commits.

```bash
python3 "$PLUGIN_ROOT/scripts/prepare_update_workspace.py" --remove <workspace_path>
```

On `STOP:`, keep the worktree and give the user its path.
