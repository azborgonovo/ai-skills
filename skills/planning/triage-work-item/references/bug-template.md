# Bug analysis comment template

Use this template when Step 3 classifies the item as a bug. It is a generic shape, not a fixed format. When a section genuinely does not apply, drop it instead of padding it. The whole comment stays within the word limit of Step 10.

```markdown
Triaged with 🤖 using <model> (<effort> effort):

**Summary**
<One or two sentences: the root cause and the recommended fix.>

**What's happening**
<At most three sentences: the mechanism, tied directly to the symptom that the reporter described. Name the concrete request, action, or flow. Do not restate the issue title in the abstract.>

**Root cause**
<The verified code path, configuration value, or data condition, with its `file:line`. When a snippet shows the bug more clearly than prose does, include it.>

```<language>
<verified code snippet>
```

<One or two sentences on why this code produces the reported symptom.>

**Why it's specific to this case** (omit when it does not apply)
<One or two sentences: why this customer, input, timing, or scale triggers the problem when others apparently do not.>

**Proposed fixes**
- <The recommended fix, in one line>.
- <An alternative with its trade-off, in one line, only when a second fix is reasonable>.
```

## Notes

- **Proposed fixes** takes a second option only where a second one is reasonable. When only one sane fix exists, say so instead of adding a strawman.
- Quote the specific lines that demonstrate the bug, and not the whole method. When the surrounding context is what makes the bug apparent, quote more.
- When the investigation reached no confident root cause, say so plainly instead of forcing the template. For example: "investigation so far narrows it to X or Y, and I cannot confirm which one without <missing piece of evidence>."
