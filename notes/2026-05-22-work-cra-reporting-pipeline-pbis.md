---
id: 2026-05-22-work-cra-reporting-pipeline-pbis
title: Work — CRA Reporting Pipeline PBIs and Test Coverage
source:
  type: aggregator_promotion
  url: null
  ingested_at: 2026-05-22T09:07:03
aggregator_ref:
  promotion_id: 8
  source_type: cluster
  source_id: 31
  promoted_at: 2026-05-22T09:07:03.835561+00:00
  provider_breakdown:
    chatgpt: 8
    claude: 36
    gemini: 27
  conversation_ids: ["chatgpt-69d6799f-f864-83e8-b7de-3d58b93db7b6", "chatgpt-69e0fd91-8314-83e8-a5ac-fe038330a0d3", "chatgpt-69e0fd91-8314-83e8-a5ac-fe038330a0d3__branch_a6c29752", "chatgpt-69e10e5f-1dc0-83e8-86bb-c82b224a0e81", "chatgpt-69e5d9c8-7dbc-83e8-9abd-60cd03401404", "chatgpt-69e9d3a5-36c8-83e8-a3d2-d26a7efacbe3", "chatgpt-69ea35be-b804-83e8-afde-c11477962c4e", "chatgpt-69fb5157-dfb4-8324-832f-17579efc31ad", "claude-4a0104e5-a22b-449f-a872-89c5acbbbb13", "claude-72f9d9e0-e872-4d65-b524-feaaaf46be27", "claude-1ea199c0-27ab-4937-9f7d-46539484833c", "claude-3e8cf501-e0c4-434a-a726-1a86c7c1f452", "claude-5f308862-c4ad-4dee-a1cc-2084e4a3a178", "claude-27f7681d-b2c4-47fd-bd51-45678e18ff46", "claude-abf27e72-1c28-4dae-8633-54bdeca671fb", "claude-429f317c-19b6-43d6-baf3-2ecd99dc54dd", "claude-e634f75b-4c20-4896-8791-6668269bf9fb", "claude-3724fbf4-d936-404a-b45d-e5e66ebd9427", "claude-33c34d6b-de61-40bc-91a3-44db6263605b", "claude-60266170-d1d4-453b-ae65-a0891646e8fe", "claude-747b111d-beda-4742-b365-5191ffd49107", "claude-58453918-68b6-4ead-8723-0676987080a3", "claude-c7d98c69-40e4-40c2-a219-438a2e3cb634", "claude-b93d3165-3572-44a7-84ae-0b4c25d525f5", "claude-7d14b23f-3b39-4df2-8ba1-dce2741318ad", "claude-af6851bf-0f3e-4cee-81b3-d7ed2cf94111", "claude-8ef42c29-25f4-48ba-81d8-8528ee00b2c6", "claude-63e9c69d-13c8-4c0c-bfe9-97ccf8acdc06", "claude-09270b8f-cffd-43c9-8fad-e2ed7a496002", "claude-68201616-35a8-4769-8803-19b5512a3eda", "claude-0caa268f-a8e3-4091-ac94-095b2a1becfa", "claude-4e4a8b5e-7c2c-4371-b7d9-538be7d5fd6b", "claude-a1188934-ec94-43d4-b99f-78560e5b74d5", "claude-d32fb132-211c-49e9-a27a-0f5381e06c7d", "claude-24b572f4-76ef-4500-bc5e-35a1481d680d", "claude-22c775c3-d828-4e54-947f-c3d41e2febc8", "claude-3f719e07-2090-4395-9ba0-f086f8a6ec25", "claude-47fda99b-63f0-4f07-855d-e4c2058fd820", "claude-297016ae-a3e9-439d-b27d-8ec961fcb777", "claude-ee745dfd-cae4-4f8e-b1bd-95af23449b2e", "claude-3ba7f98e-4f8b-48b2-997a-29af0cf81b05", "claude-21bba1f6-ed6c-4b35-a210-b3c03f1babb6", "claude-ede2534a-ac87-411b-9708-081f04b5e176", "claude-03fa6765-2d20-4fe0-880d-436df78e138c", "gemini-gemini-339b1973b6dfcf62", "gemini-gemini-b7740915cf968dfe", "gemini-gemini-123333687776dc2e", "gemini-gemini-21615ed172e018a7", "gemini-gemini-e8f57b60768652ad", "gemini-gemini-420872b2996d0b6c"]
type: synthesis
domain: work
tags: [azure devops, databricks, pbi, unit testing, ci cd, data pipelines, maq software]
key_concepts: [CRA, ADF, NB_Utils, NB_Config_Parser, Azure Data Factory, Output Report 1.2]
revision_history:
  - 2026-05-22: promoted from aggregator
---

# Work — PBI and CRA Reporting Pipeline (MAQ Software / Microsoft)

## Summary
71 conversations covering the technical delivery work at MAQ Software on the Microsoft CRA (Client Reporting Analytics) project. The cluster spans user story authoring for Azure DevOps, CI/CD pipeline setup for Databricks notebook testing, AQA end-to-end testing specs, and performance testing for data ingestion pipelines. This is the core delivery artefact record for your Associate Technical PM role.

## Key Points
- The project involves Azure Data Factory (ADF) ingestion pipelines for tenant data refresh and public dataset refresh, tested via unit tests in Databricks notebooks.
- Six key stories were tracked: CI/CD PR validation pipeline, tech debt on test coverage for ADF pipelines, performance testing for tenant data load, unit tests for NB_Utils/NB_Config_Parser helpers, background dependency mapping, and silent worksheet pre-generation.
- CI/CD story: set up GitHub Actions (or Azure DevOps pipeline) to run Databricks notebook unit tests on every PR — ensuring code changes don't break pipeline contracts before merge.
- CRA performance story: ≥85% line coverage on helper cells, negative-path tests for exception contracts (missing source columns, all-zero weights, unknown bankSize, overlapping bonus ranges), each asserting exception type AND verbatim error message.
- Output Report 1.2 AQA spec: end-to-end testing user stories combined across layout, payload validation, and API contract testing.

## Detail
You used Claude as a PBI authoring assistant — providing story titles and acceptance criteria, then generating full user stories in Azure DevOps format (Title, Description, Acceptance Criteria, Definition of Done). The stories are consistently structured around "As a Data Engineer, I want X so that Y" with measurable exit criteria.

The CI/CD pipeline story is architecturally important: it closes the gap between local Databricks notebook development and automated PR validation, preventing regressions from landing in shared branches. The performance testing story is about throughput measurement, concurrency validation, and bottleneck identification — not just correctness, but scalability at production data volumes.

The CRA exception contract story has the most precise spec: every public helper in NB_Utils, NB_Config_Parser, and compute helpers needs ≥1 happy + ≥1 negative test, with specific boundary conditions for `_validate_bonus_table` (empty, single, ascending, descending, overlap, missing key, non-numeric).

## Related Conversations
- `claude-2026-05-14` — CI/CD pipeline and test coverage enhancement (story authoring session)
- `claude-2026-05-14` — Combine AQA end-to-end testing user stories for Output Report 1.2
- `claude-2026-05-14` — API payload for create layout test case

## Open Questions
- Were these stories completed and merged? The conversations are from May 2026 — likely still in flight at the time of export.
- The CI/CD pipeline story: what tooling was selected — Azure DevOps Pipelines or GitHub Actions?
