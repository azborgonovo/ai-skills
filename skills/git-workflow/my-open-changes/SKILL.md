---
name: my-open-changes
description: >
  Lists the open merge requests or pull requests that the user authored or is assigned to, across
  every project on the code host. For each one it reports a one-line summary, the creation date,
  the reviewers, the merge state, the link, and a link to its work item in the tracker. It discovers
  the code host (GitLab, GitHub, or any other that tool discovery can reach) and the tracker (Jira,
  GitHub Issues, GitLab Issues, Linear, or another) instead of assuming them. It changes nothing.
  Use when the user asks for their MRs or PRs, what they opened or is assigned to them, what waits on
  review, or the status of their open work. Use it also when the user wants their changes listed
  with the tickets behind them.
argument-hint: "[host | person | state]"
---

# My Open Changes

A "change" is a merge request, a pull request, or what the host calls the same thing. A "work item" is a ticket, an issue, or a story in a tracker. **Never** approve, merge, comment on, or edit a change.

Filter every API response with `jq` to the fields that you need, because full objects carry diffs and long descriptions that fill the context.

## Step 1: Find the code host

Use the host that the user names. Otherwise, read the `origin` remote of the current repository. When that does not settle it, check which CLIs are logged in, with `glab auth status` and `gh auth status`. When no CLI is present, search for the host tools with a keyword `ToolSearch`, such as `merge request list`.

## Step 2: List the changes

Take the open changes that the user authored or is assigned to, across every project that is not archived. One command per host fetches both lists, and keeps each change once when it is in both. It also pulls the work-item keys and the links out of each description, so that only the first 300 characters of the text come back. The full description of a long list fills the context.

```bash
glab api user | jq '{username, name}'
q='merge_requests?state=opened&non_archived=true&per_page=100&scope='
jq -n --argjson a "$(glab api "${q}created_by_me")" --argjson b "$(glab api "${q}assigned_to_me")" '
  def refs: [scan("https?://[^\\s)>\\]`\"]+|[A-Z][A-Z0-9]+-[0-9]+") | sub("[.,:;]+$"; "")] | unique;
  [$a[], $b[]] | unique_by(.web_url)
  | map({ref: .references.full, url: .web_url, project_id, iid, title, draft, state: .detailed_merge_status, created: .created_at[0:10],
         reviewers: [.reviewers[] | {name, username}],
         keys: ((.title + " " + .source_branch) | [scan("[A-Z][A-Z0-9]+-[0-9]+")] | unique),
         description_refs: (.description // "" | refs), description: (.description // "" | .[0:300])})'
```

```bash
gh api graphql -f query='{viewer{login} a:search(query:"is:pr is:open archived:false author:@me",type:ISSUE,first:100){...F} b:search(query:"is:pr is:open archived:false assignee:@me",type:ISSUE,first:100){...F}} fragment F on SearchResultItemConnection{nodes{...on PullRequest{url title createdAt isDraft headRefName body mergeStateStatus reviewDecision reviewRequests(first:10){nodes{requestedReviewer{...on User{login name}...on Team{slug}}}} latestReviews(first:10){nodes{author{login}}} closingIssuesReferences(first:5){nodes{url}}}}}' --jq '
  def refs: [scan("https?://[^\\s)>\\]`\"]+|[A-Z][A-Z0-9]+-[0-9]+") | sub("[.,:;]+$"; "")] | unique;
  .data as $d | {me: $d.viewer.login, changes: ([$d.a.nodes[], $d.b.nodes[]] | unique_by(.url)
  | map(. + {created: .createdAt[0:10], keys: ((.title + " " + .headRefName) | [scan("[A-Z][A-Z0-9]+-[0-9]+")] | unique), body_refs: (.body // "" | refs), body: (.body // "" | .[0:300])}))}'
```

The username from `glab api user`, or `me` on GitHub, is the user, for "You" in the report. On GitHub, a reviewer is a requested reviewer or the author of a review. When one list returns 100 changes, page through it, with `&page=2` on GitLab or `after:` on GitHub.

## Step 3: Find the work item of each change

Look in this order, and stop at the first match:

1. A work-item URL in the description refs, such as `https://<site>.atlassian.net/browse/KEY-123` or an issue URL on the code host.
2. A key from `keys`, which come from the title and the source branch, as in `fix(KEY-123): ...` or `feat/KEY-123-...`.
3. The issues that the host links to the change: `closingIssuesReferences` on GitHub, or `glab api "projects/<project_id>/merge_requests/<iid>/closes_issues"` on GitLab.

A key without a URL needs the base URL of its tracker. Take the base from a full URL that another change in the list carries. When none does, take it from a tracker tool that is connected, such as a Jira or a Linear MCP server or CLI. When neither gives it, show the bare key and say once that the base URL is unknown. **Never** guess a tracker domain, because a wrong domain gives a link that looks right and leads nowhere.

When a change names more than one key, the key in the title or the branch is the main one. The other keys in the description are related work items. They get links by the same rule as the main one. When a change names no work item, write "None", and give a design record or document that the description links to in its place.

## Step 4: Find the state of each change

Write the state in plain words. "Draft" comes first, whatever the host says.

| GitLab `detailed_merge_status` | GitHub `mergeStateStatus` and `reviewDecision` | State |
|---|---|---|
| `draft_status` | `isDraft` is true | Draft |
| `not_approved` | `BLOCKED` with `REVIEW_REQUIRED` | Open, not approved |
| `requested_changes` | `CHANGES_REQUESTED` | Open, changes requested |
| `discussions_not_resolved` | | Open, unresolved threads |
| `ci_must_pass`, `status_checks_must_pass` | `UNSTABLE` | Open, CI failed |
| `ci_still_running` | | Open, CI still running |
| `need_rebase` | `BEHIND` | Open, needs a rebase |
| `conflict` | `DIRTY` | Open, has conflicts |
| `merge_request_blocked` | | Open, blocked by `<ref>` |
| | `BLOCKED` with `APPROVED` | Open, blocked by a branch rule |
| `mergeable` | `CLEAN`, `HAS_HOOKS` | Open, can merge |
| `unchecked`, `checking`, `preparing` | `UNKNOWN` | Open, merge state not computed |

For any other value, describe the reason that the host gives for it. `merge_request_blocked` means that another merge request must merge first, and that one is the fact the user acts on. Name each open blocker from `glab api "projects/<project_id>/merge_requests/<iid>/blocks" | jq '[.[].blocking_merge_request | select(.state == "opened") | .references.full]'`.

## Step 5: Report

Open with one sentence that gives the count of changes and how many are drafts. Then give one table, for all hosts. A terminal wraps a wide table into an unreadable block, so keep every cell short:

| # | Change | Created | Work item | What it does | Reviewers | State |
|---|---|---|---|---|---|---|
| 1 | [project!123](link) | 2026-11-20 | [KEY-123](link) | Moves the transactional mail sender to a subdomain. | Jane Doe, You, Bot +2 | Open, not approved |

- **Change**: the short reference of the host, such as `project!iid` on GitLab or `repo#number` on GitHub.
- **Created**: the date that the host created the change, as `YYYY-MM-DD`.
- **What it does**: one line of at most 15 words, from the title and the description, that says what the change does and why.
- **Reviewers**: at most three display names, then "+N" for the rest. If a name is empty or an email address, show the username. Write "You" for the user.
- **State**: the plain words from Step 4.

Under the table, list the related work items, as links, with the changes that name them. Add nothing else.
