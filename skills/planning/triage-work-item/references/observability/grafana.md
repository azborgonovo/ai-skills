# Observability adapter: Grafana

Mechanics for corroborating a hypothesis against Grafana. Read this file at Step 8, for a Grafana stack.

**Status**: the commands and flags below match `gcx` 1.10.0. The surface moves between releases. When a command fails on a flag or a usage error, run `gcx <group> <command> --help`.

## Tooling

Use the `gcx` CLI over Bash. Run `gcx config check` first. It shows the active context, which decides the Grafana stack that every query reads. When `gcx` is absent, use the best-effort path of Step 8, with the `ToolSearch` keyword `grafana`.

Each query command takes the datasource UID with `-d <uid>`. Logs, metrics, and traces live in separate datasources. A context can set a default UID per signal, and `gcx config check` shows it. For a signal with no default, find the UID with one `gcx datasources list -o json` call, which gives the `type` of each datasource.

Size the time range to the incident window that the issue dates give, and not to a fixed default. A range that misses the window returns an empty result that looks like "no data". Use `--since <duration>`, or `--from` and `--to`, which take RFC 3339, a Unix timestamp, or a relative time such as `now-1h`.

## What to query

Look for the specific error, timeout, or pattern that the issue describes:

- **Logs, in Loki**: the exact error message, or a request path from your hypothesis, scoped to the service label and the time range. `gcx logs query -d <uid> '{service_name="<svc>"} |= "<error>"' --since <window> -o json`. The default `--limit` is 50 lines.
- **Metrics, in Prometheus**: an error-rate or latency series for the endpoint you suspect, to confirm that the symptom is real and that it occurs now. `gcx metrics query -d <uid> '<PromQL>' --since <window> -o json`.
- **Traces, in Tempo**: a slow or failing trace for the operation, to confirm where time or errors accumulate along the call path. `gcx traces query -d <uid> '{ resource.service.name = "<svc>" && status = error }' --since <window> -o json` returns trace IDs. Then read one with `gcx traces get -d <uid> <trace-id> --llm -o json`.

A wrong label returns an empty result that looks like "no data". When a query returns nothing, list the label names with `gcx logs labels -d <uid> -o json` or `gcx metrics labels -d <uid> -o json`, then fix the selector.

## Retention window, which is the Step 8 gate

Hosted Loki and Tempo retention commonly runs 14 to 30 days. Prometheus metrics often retain longer, so an aggregate error-rate query can still help after the raw logs age out.
