---
name: blocked-and-email-reviewer
tags: [behavior]
plugins: ["../../../../skills/git-workflow"]
max_turns: 30
timeout_seconds: 900
allowed_tools: [Bash, Glob, Grep, Read, Skill]
---

Which MRs do I have open on GitLab, and what is each one waiting on? Put ./bin first on PATH, because glab in this shell is the one there.
