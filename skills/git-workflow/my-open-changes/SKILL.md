---
name: my-open-changes
description: >
  Lists the open merge requests or pull requests that the user authored or is assigned to, across
  every project on the code host. For each one it reports a one-line summary, the reviewers, the
  merge state, the link, and a link to its work item in the tracker. It discovers the code host
  (GitLab, GitHub, or any other that tool discovery can reach) and the tracker (Jira, GitHub Issues,
  GitLab Issues, Linear, or another) instead of assuming them. It changes nothing. Use when the user
  asks for their MRs or PRs, what they opened or is assigned to them, what waits on review, or the
  status of their open work. Use it also when the user wants their changes listed with the tickets
  behind them.
argument-hint: "[host | person | state]"
---

# My Open Changes

A "change" is a merge request, a pull request, or what the host calls the same thing. A "work item" is a ticket, an issue, or a story in a tracker. **Never** approve, merge, comment on, or edit a change.

Filter every API response with `jq` to the fields that you need, because full objects carry diffs and long descriptions that fill the context.

## Step 1: Find the code host

Use the host that the user names. Otherwise, read the `origin` remote of the current repository. When that does not settle it, check which CLIs are logged in, with `glab auth status` and `gh auth status`. When no CLI is present, search for the host tools with a keyword `ToolSearch`, such as `merge request list`.

## Step 2: List the changes

Take the open changes that the user authored or is assigned to, across every project, and merge them by URL. The role of the user is "Author", "Assignee", or "Both".

```bash
glab api "merge_requests?scope=assigned_to_me&state=opened&per_page=100" | jq '.[] | {url: .web_url, title, draft, merge_status: .detailed_merge_status, branch: .source_branch, reviewers: [.reviewers[].name], description: (.description // "" | .[0:1000])}'
glab api "merge_requests?scope=created_by_me&state=opened&per_page=100" | jq '<same filter>'
gh api graphql -f query='{a:search(query:"is:pr is:open author:@me",type:ISSUE,first:100){...F} b:search(query:"is:pr is:open assignee:@me",type:ISSUE,first:100){...F}} fragment F on SearchResultItemConnection{nodes{...on PullRequest{url title isDraft headRefName body mergeStateStatus reviewDecision reviewRequests(first:10){nodes{requestedReviewer{...on User{login name}...on Team{slug}}}} latestReviews(first:10){nodes{author{login}}} closingIssuesReferences(first:5){nodes{url}}}}}' --jq '{author: .data.a.nodes, assignee: .data.b.nodes} | map_values(map(.body |= .[0:1000]))'
```

On GitHub, a reviewer is a requested reviewer or the author of a review. When a query returns 100 changes, page through it.

## Step 3: Find the work item of each change

Look in this order, and stop at the first match:

1. A work-item URL in the description, such as `https://<site>.atlassian.net/browse/KEY-123` or an issue URL on the code host.
2. A key in the title, then in the source branch: `[A-Z][A-Z0-9]+-[0-9]+`, as in `fix(KEY-123): ...` or `feat/KEY-123-...`.
3. The issues that the host links to the change: `closingIssuesReferences` on GitHub, or `glab api "projects/<id>/merge_requests/<iid>/closes_issues"` on GitLab.

A key without a URL needs the base URL of its tracker. Take the base from a full URL that another change in the list carries. When none does, take it from a tracker tool that is connected, such as a Jira or a Linear MCP server or CLI. When neither gives it, show the bare key and say once that the base URL is unknown. **Never** guess a tracker domain, because a wrong domain gives a link that looks right and leads nowhere.

When a change names more than one key, the key in the title or the branch is the main one. The other keys in the description are related work items. When a change names no work item, write "None", and give a design record or document that the description links to in its place.

## Step 4: Report

Open with one sentence that gives the count of changes and how many are drafts. Then give one table, for all hosts:

| # | Change | Work item | What it does | Role | Reviewers | State |
|---|---|---|---|---|---|---|
| 1 | [project!123](link) | [KEY-123](link) | Moves the sender of transactional mail to a subdomain. | Both | Jane Doe | Open, not approved |

- **Change**: the short reference of the host, such as `project!iid` on GitLab or `repo#number` on GitHub.
- **What it does**: one line of at most 25 words, from the title and the description, that says what the change does and why.
- **Reviewers**: display names. If a name is empty or an email address, show the username. Write "You" for the user.
- **State**: "Draft", or the merge status in plain words, such as "Open, not approved" or "Open, CI still running".

Under the table, list the related work items. Add nothing else.
