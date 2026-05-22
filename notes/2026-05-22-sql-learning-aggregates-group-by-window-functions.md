---
id: 2026-05-22-sql-learning-aggregates-group-by-window-functions
title: SQL Learning — Aggregates GROUP BY and Window Functions
source:
  type: aggregator_promotion
  url: null
  ingested_at: 2026-05-22T09:15:15
aggregator_ref:
  promotion_id: 24
  source_type: cluster
  source_id: 15
  promoted_at: 2026-05-22T09:15:15.681649+00:00
  provider_breakdown:
    chatgpt: 5
    claude: 0
    gemini: 7
  conversation_ids: ["chatgpt-14ef19a2-5266-4960-8ce6-f25103b4f017", "chatgpt-68db7371-8c28-8322-b588-394316a9062b", "chatgpt-695dee42-5c94-8321-9e9c-c55486b16388", "chatgpt-69649374-2b6c-8321-9437-23767d05ac96", "chatgpt-b2fa5229-9a15-478d-b96c-aaa665d014ce", "gemini-gemini-75d552bedcf8f78c", "gemini-gemini-3997b3ef40f255f4", "gemini-gemini-0eda005880b90f01", "gemini-gemini-0fdc5d0294e0fd6a", "gemini-gemini-aca491503b4a7f93", "gemini-gemini-cec20d0cd5ae2ad1", "gemini-gemini-7d0c8a1fbfbfedd6"]
type: synthesis
domain: learning
tags: [sql, window functions, group by, learning, data engineering]
key_concepts: [PARTITION BY, OVER clause, SUM aggregate, running total, window frame]
revision_history:
  - 2026-05-22: promoted from aggregator
---

# SQL Learning — Exercises and Window Functions

## Summary
12 conversations working through SQL exercises, primarily aggregate functions, GROUP BY semantics, and window functions. The learning was hands-on — you encountered specific errors and asked why the intuitive query doesn't work, building up from first principles to window function fluency.

## Key Points
- `SUM(salary)` without GROUP BY fails because SQL can't reconcile multi-row columns (Name: 4 rows) with a single aggregate value (SUM: 1 row) — the types conflict structurally.
- GROUP BY solves the aggregation problem but collapses rows — you lose per-row detail. If you need both the per-row value and the aggregate (e.g., salary vs department total), you need a window function.
- Window function syntax: `SUM(salary) OVER (PARTITION BY department)` — computes the aggregate per partition but keeps all rows visible. No GROUP BY needed.
- `PARTITION BY` in window functions is the equivalent of GROUP BY, but non-collapsing. Think of it as "group for the purpose of the window, but don't collapse the result set."
- `ORDER BY` inside `OVER()` changes the window function's behaviour: `SUM(salary) OVER (ORDER BY hire_date)` computes a running total, not a total per group.

## Detail
The core learning moment was understanding why `SUM(salary)` causes an error. The conceptual model: SQL is trying to build a result table. `Name` wants 4 rows, `SUM(salary)` wants 1 row — SQL can't build a table with mismatched row counts, so it errors. GROUP BY tells SQL to collapse the Name column to groups, making the row counts match.

The window function breakthrough was the `PARTITION BY` concept: it groups rows for the calculation but doesn't collapse them in the output. The result is that each row shows its own salary alongside the department's total salary — both available in the same result set without a self-join.

Running totals (cumulative SUM with ORDER BY) are a common interview question: `SUM(salary) OVER (ORDER BY hire_date ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)`. The default frame with ORDER BY is already cumulative, but being explicit about the frame clause is good practice.

## Related Conversations
- `gemini-2026-01-15` — Why simple SUM(salary) won't work (aggregate vs row count conflict)
- `gemini-2026-01-15` — This is done, let's go to next exercise (iterative exercise progression)
- `gemini-2026-01-16` — SELECT (further SQL exercises)

## Open Questions
- What level of SQL was the learning target — interview prep, day-to-day analytics, or something more advanced (CTEs, recursive queries, optimisation)?
- The exercises were done in January 2026 — has the SQL skill been actively used since, or does it need a refresher?
