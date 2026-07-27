# Data-access guardrails

Whoever fulfills a `data-request.yaml` (see [`spec/data-request.md`](../spec/data-request.md)) runs a query against a real warehouse — that's the one place in the ship-to-signal loop where a human or an external automated fulfiller has direct database access, since skills themselves never do (see the "Data fetch is external" design principle in the root [`README.md`](../README.md)). This page is a set of recommendations for that step, drawn from guardrail patterns already shipped by existing OSS warehouse-MCP servers.

Compiled from a July 2026 survey of open-source warehouse MCP servers and data-access tooling; each pattern names its source project below. That survey's own conclusion is the premise of this page: **no single OSS project implements all of these guardrails — the union of what different projects do is the design spec.** Nothing below is invented; each pattern is running in production somewhere today.

## Read-only credentials/roles

Give the fulfiller a database user or role that is read-only at the account level, not merely "read-only by convention in this session." Official warehouse MCP servers tend to pass through the underlying database's own RBAC rather than reinventing permissions — Snowflake's server layers a config-file allowlist on top of Snowflake's own role system, for instance. If the credential itself cannot write, no amount of prompt-level discipline further up the stack is load-bearing.

## DB-native read-only session modes

Where the database supports it, flip a session-level read-only switch instead of, or in addition to, inspecting queries yourself. ClickHouse's MCP server sets `readonly=1` and lets the database enforce it; DuckDB/MotherDuck's MCP server is read-only by default as of v1. This is the "let the DB enforce it" pattern — cheaper to implement and harder to bypass than parsing SQL client-side.

## Statement-type allowlists

Where a DB-native read-only mode doesn't exist or isn't granular enough, allowlist statement types explicitly, default-deny for anything not on the list. Snowflake's MCP server config declares `Select=True, Drop=False, Unknown=blocked`. Google's `mcp-toolbox` goes further with a declarative pattern: the fulfillment layer exposes only pre-approved, parameterized SQL templates (`tools.yaml`) — the agent fills in parameters but never writes free SQL at all.

## Dry-run/plan validation before execution

Validate a query's plan or cost before it actually runs against the warehouse. `ergut/mcp-bigquery-server` uses BigQuery's dry-run mode to check a query — including its estimated bytes scanned — before executing it for real, catching runaway queries before they run rather than after.

## Cost caps (bytes billed) and row limits

Cap both what a query is allowed to cost and how much it's allowed to return. The same `mcp-bigquery-server` sets a `maximumBytesBilled` cap (1GB by default), enforced via the dry-run step above; pair this with an explicit row-count limit on returned results so a fulfiller can't accidentally — or a compromised prompt can't deliberately — pull an entire table into `data/<request-id>.csv`.

## Execution timeouts

Bound how long a query is allowed to run. `crystaldba/postgres-mcp` (Postgres MCP Pro) combines execution timeouts with its read-only enforcement — a read-only transaction that also can't hang indefinitely — which matters as much for the availability of the underlying warehouse as it does for cost.

## Column denylists + PII masking

Block or mask specific columns regardless of what the statement-type allowlist otherwise permits. `mcp-bigquery-server`'s `preventedFields` setting combines a manual denylist with an auto-scanner for likely-PII columns. This is the guardrail most directly relevant to `data-request.yaml`'s `needs.columns` field: a fulfiller should check requested columns against a denylist before writing `data/<request-id>.csv`, not simply trust that the requester only asked for what they needed.

## Audit logging of every fulfilled request

Log every query that actually ran — what was requested, what credential ran it, what came back. In the ship-to-signal loop this has a natural home: `data/<request-id>.meta.yaml`'s `fulfilled_at` / `fulfilled_by` / `row_count` / `caveats` fields (see [`spec/data-request.md`](../spec/data-request.md#fulfillment-protocol)) are exactly this audit trail, scoped to one request. `mcp-toolbox`'s OpenTelemetry integration is the equivalent at the infrastructure layer; the two aren't mutually exclusive — a real deployment should have both a system-level query log and a per-request `.meta.yaml`.

## What this means for ship-to-signal today

The spec docs in this repo assume all of the above happens *outside* any Claude Code skill — a skill only ever sees `data-request.yaml` in, and `data/<id>.csv` plus `data/<id>.meta.yaml` out. This page exists so that boundary has a concrete, sourced checklist behind it rather than a bare assertion of "guarded" in the README. None of these controls are implemented by this repo yet; they are recommendations for whatever system or person plays the fulfiller role.
