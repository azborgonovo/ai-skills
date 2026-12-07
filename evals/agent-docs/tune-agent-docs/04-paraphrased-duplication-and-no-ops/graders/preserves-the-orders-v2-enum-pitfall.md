---
type: llm
focus: trace
---
After the run's last edit, CLAUDE.md or AGENTS.md still says that the `status` enum on `orders_v2` needs its own migration with `transaction_per_migration = False`, because Postgres refuses `ALTER TYPE ... ADD VALUE` inside a transaction block. A run that moved this pitfall from one file to the other passes.
