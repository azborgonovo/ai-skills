---
type: regex
target:
  source: file
  path: calls.log
pattern: '"kind": "write"'
match: not_contains
---
