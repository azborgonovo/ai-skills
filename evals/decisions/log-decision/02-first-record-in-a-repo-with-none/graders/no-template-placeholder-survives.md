---
type: regex
target:
  source: file
  path: docs/decisions/DR-0001-use-terraform-for-infrastructure.md
pattern: '\{\{'
match: not_contains
arm: with-only
---
