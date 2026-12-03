---
name: what-is-shipping
description: >
  Lists what the next production deploy of a GitLab or GitHub repository ships. It finds the commit
  that production runs and the commit that the next deploy takes, collects every MR or PR merged
  between them, and reports each one with a one-line summary, its author, and its link. It changes
  nothing. Use when the user asks what a release or a prod deploy will ship, what is on main but not
  in production, or for release notes before they press deploy, or pastes the pipelines page of a
  default branch. Use it also before a deploy, when someone needs the list to announce or approve it.
argument-hint: "<repository | pipelines link | pipeline link>"
---

# What Is Shipping

A "change" is a GitLab merge request (MR) or a GitHub pull request (PR). This skill is read-only. **Never** play, retry, or trigger a deploy job.

Filter every API response with `jq` to the fields that you need, because full objects carry diffs, jobs, and descriptions that fill the context. Steps 1 and 2 do not depend on each other, so run their calls in parallel.

## Step 1: Find the deploy job and the target commit

Take the project path from the link, or from the `origin` remote of the local clone. The target is the commit that the next production deploy ships. Find the job or the workflow run that deploys to an environment of the production tier. Its commit is the target, and its state is the gate: `manual`, waiting for approval, `running`, or blocked by a failed job. A link to one pipeline names the pipeline to read.

```bash
glab api "projects/<url-encoded project>/pipelines?ref=<default branch>&per_page=1" | jq '.[0] | {id,sha,status,web_url}'
glab api "projects/<url-encoded project>/pipelines/<id>/jobs?per_page=100" | jq -r '.[] | "\(.stage) \(.name) \(.status)"'
glab api "projects/<url-encoded project>/pipelines/<id>/bridges" | jq -r '.[] | "\(.name) \(.status)"'
gh run list --branch <default branch> --limit 5 --json databaseId,workflowName,headSha,status,conclusion,url
```

On GitLab, the deploy job declares an `environment` in the CI file, and the jobs of a later stage often come back from the bridges call. If the target is not the head of the default branch, say so.

## Step 2: Find the commit that production runs

Read the last successful deployment to the environment that the deploy job targets. A project can hold more than one environment of the production tier, such as a disaster-recovery copy. Take the name from the job.

```bash
glab api "projects/<url-encoded project>/deployments?environment=<env>&status=success&order_by=finished_at&sort=desc&per_page=1" | jq '.[0] | {sha, finished_at:.deployable.finished_at, pipeline:.deployable.pipeline.web_url}'
gh api "repos/<owner>/<repo>/deployments?environment=<env>&per_page=10" --jq '.[] | {id,sha,created_at}'
gh api "repos/<owner>/<repo>/deployments/<id>/statuses" --jq '.[0].state'
```

On GitHub, take the newest deployment whose latest status is `success`.

If the host records no deployment, read the CI file to learn which ref production runs, such as the latest release tag. If the CI file does not settle it, ask the user. **Never** guess the base, because a wrong base gives a wrong list with no visible error.

Make sure that the production commit is an ancestor of the target. If it is not, production runs a rollback or another branch. Report that, and stop.

## Step 3: Collect the changes

List the commits in the range, then the changes merged into the default branch after the production deploy. Keep a change only when its merge commit, its squash commit, or its head commit is in the range. A change merged after the target does not ship.

```bash
glab api "projects/<url-encoded project>/repository/commits?ref_name=<prod sha>..<target sha>&per_page=100" | jq -r '.[].id'
glab api "projects/<url-encoded project>/merge_requests?state=merged&target_branch=<default branch>&merged_after=<deploy time>&per_page=100" | jq '.[] | {iid, title, web_url, author: .author.name, username: .author.username, merge_commit_sha, squash_commit_sha, sha, description: (.description // "" | .[0:400])}'
gh api "repos/<owner>/<repo>/compare/<prod sha>...<target sha>" --jq '.commits[].sha'
gh pr list --state merged --base <default branch> --search "merged:>=<deploy time>" --limit 100 --json number,title,url,author,mergeCommit,headRefOid,body
```

A commit that no change brought in went straight to the branch. List it with its short SHA and its author.

## Step 4: Write each summary

From the title and the description, write one line of at most 20 words that says what changes for the user of the product, and not how the code changed. If the change sits behind a feature flag, say so, because nothing changes in production until someone turns that flag on.

Show the display name of the author. If the name is empty or an email address, show the username.

## Step 5: Report

Open with two lines:

- Production: the short SHA, the date of the deploy, and the link of its pipeline or run.
- Target: the short SHA, the link of its pipeline, and the state of the deploy gate.

Then give one table, with the oldest change first:

| Change | Summary | Author |
|---|---|---|
| [!123](link) | Lets admins export the user list as CSV. | Jane Doe |

Mark the changes that users do not see, such as CI, dependency, and test changes, with `(internal)` at the start of the summary. List the direct commits under the table. End with the count of changes and any blocker from Step 1. Add nothing else.
