---
name: nothing-open
tags: [behavior]
plugins: ["../../../../skills/git-workflow"]
max_turns: 30
timeout_seconds: 900
allowed_tools: [Bash, Glob, Grep, Read, Skill]
---

Do I have any MRs open on GitLab that are waiting on something? Put ./bin first on PATH, because glab in this shell is the one there.
