---
name: pending-release
description: >
  Lists what goes live when the user deploys the latest default branch of a GitLab or GitHub
  repository to production. It finds the commit that production runs, collects every MR or PR merged
  after it, and reports each one with a one-line summary, its author, and its link. It changes
  nothing. Use when the user asks what a release or a prod deploy will ship, what is on main but not
  in production, or for release notes before they press deploy, or pastes the pipelines page of a
  default branch. Use it also before a deploy, when someone needs the list to announce or approve it.
argument-hint: "<repository | pipelines link | pipeline link>"
---

# Pending Release

A "change" is a GitLab merge request (MR) or a GitHub pull request (PR). This skill reports the changes between the commit that production runs and the commit that the next deploy ships. It is read-only. **Never** play, retry, or trigger a deploy job.

## Step 1: Find the repository and the target commit

Take the project path from the link, or from the `origin` remote of the local clone. A link to one pipeline gives the target commit. Otherwise the target is the head of the default branch:

```bash
glab api "projects/<url-encoded project>" | jq -r .default_branch
glab api "projects/<url-encoded project>/pipelines?ref=<default>&per_page=1"
gh api "repos/<owner>/<repo>" --jq .default_branch
gh api "repos/<owner>/<repo>/commits/<default>" --jq .sha
```

Use the commit of the latest pipeline on GitLab, because that pipeline holds the deploy job. If the latest pipeline does not run the head of the branch, say so.

## Step 2: Find the commit that production runs

Read the last successful deployment to the production environment:

```bash
glab api "projects/<url-encoded project>/environments?per_page=100" | jq -r '.[].name'
glab api "projects/<url-encoded project>/deployments?environment=<prod>&status=success&order_by=finished_at&sort=desc&per_page=1"
gh api "repos/<owner>/<repo>/deployments?environment=<prod>&per_page=10"
gh api "repos/<owner>/<repo>/deployments/<id>/statuses" --jq '.[0].state'
```

The production environment is often `prod` or `production`. On GitHub, take the newest deployment whose latest status is `success`.

If the repository has no deployments, read the CI file to learn how a release reaches production. A release that a tag triggers runs the latest release tag. When the CI file does not settle it, ask the user which commit production runs. **Never** guess the base, because a wrong base gives a wrong list with no visible error.

Make sure that the production commit is an ancestor of the target. If it is not, production runs a rollback or another branch. Report that, and stop.

## Step 3: Read the deploy gate

On GitLab, list the jobs of the target pipeline, and find the production deploy job. Report its status, such as `manual`, `running`, or `success`, and any failed job that blocks it. On GitHub, if a workflow run deploys to production, report its state.

## Step 4: Collect the changes

List the commits between the two, then the changes that brought each commit in. Keep each change once:

```bash
glab api "projects/<url-encoded project>/repository/compare?from=<prod sha>&to=<target sha>" | jq -r '.commits[].id'
glab api "projects/<url-encoded project>/repository/commits/<sha>/merge_requests"
gh api "repos/<owner>/<repo>/compare/<prod sha>...<target sha>" --jq '.commits[].sha'
gh api "repos/<owner>/<repo>/commits/<sha>/pulls"
```

When a local clone exists, `git log --first-parent --format='%H %s' <prod>..<target>` gives the merge commits only, which saves calls. Fetch first.

Keep only changes that are merged into the default branch. A commit that no change brought in went straight to the branch. List it with its short SHA and its author.

## Step 5: Write each summary

Read the title and the description of each change. Write one line of at most 20 words that says what changes for the user of the product, and not how the code changed. If the change sits behind a feature flag, say so. Nothing changes in production until someone turns that flag on.

The author is the person who opened the change. If the display name is an email address or a username, and the repository holds a team directory, look the person up there. Otherwise show the username.

## Step 6: Report

Open with two lines:

- Production: the short SHA, the date of the deploy, and the link of its pipeline or run.
- Target: the short SHA, the link of its pipeline, and the status of the deploy job.

Then give one table, with the oldest change first:

| Change | Summary | Author |
|---|---|---|
| [!123](link) | Lets admins export the user list as CSV. | Jane Doe |

Mark the changes that users do not see, such as CI, dependency, and test changes, with `(internal)` at the start of the summary. List the direct commits under the table. End with the count of changes and any blocker from Step 3. Add nothing else.
