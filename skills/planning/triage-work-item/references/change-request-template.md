# Change-request analysis comment template

Use this template when Step 3 classifies the item as a change request, which covers non-behavioral work too. It is a generic shape, not a fixed format. When a section genuinely does not apply, drop it instead of padding it. A small, contained change rarely has a meaningful "risks" angle.

```markdown
Triaged with 🤖 using <model> (<effort> effort):

**Summary**
<The recommended approach, the effort, and the decision that blocks the work, if any. The sections below support this, and do not repeat it.>

**How it works today**
<The current mechanism, tied to the code path, in one or two sentences. Name a caller only when the change breaks it. For non-behavioral work, give the current state that drives the request, such as the current structure, the current test coverage, or the current performance.>

**What must change**
<The end state, precise enough that "done" is unambiguous. For non-behavioral work, give the concrete end state, such as "the module splits into X and Y" or "the job runs incrementally instead of full-table".>

**Proposed approach**
- <Repo or component>: <what changes, and not how>.
- <Repo or component>: <what changes, and not how>.

<The rollout order, when the order matters.>

**Risks / open questions** (omit when they do not apply)
- <A decision that needs a stakeholder, a data migration, or a caller that breaks.>

**Rough effort**
<small | medium | large>, <one-line reason tied to what the approach actually touches>.
```

## Notes

- **Proposed approach** gives a second approach only where a genuine choice exists, with its trade-off, and picks one.
- **Rough effort** is a relative sizing signal, and not a commitment. Calibrate it to obvious signals: one file against several services or teams, a needed data migration, and a design or product input needed before work starts. Do not give a precise estimate.
- When the investigation reached no confident approach, say so plainly instead of forcing the template. For example: "the current mechanism is clear, and the approach depends on whether <X> is in scope, which needs a product decision."
