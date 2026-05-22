---
id: 2026-05-22-local-ai-tooling-lm-studio-ollama-setup
title: Local AI Tooling — LM Studio Ollama and Dev Environment Setup
source:
  type: aggregator_promotion
  url: null
  ingested_at: 2026-05-22T09:11:55
aggregator_ref:
  promotion_id: 17
  source_type: cluster
  source_id: 19
  promoted_at: 2026-05-22T09:11:55.553197+00:00
  provider_breakdown:
    chatgpt: 14
    claude: 2
    gemini: 1
  conversation_ids: ["chatgpt-687f5502-08f0-8013-86e8-90c0e8be14a2", "chatgpt-689d81cc-fb18-8325-945c-bf9d823fdb5c", "chatgpt-691582d8-d910-8322-938f-b1e6dd952d83", "chatgpt-6915bd3e-4db0-8323-85a2-14f72713e91e", "chatgpt-691ab8fd-4aa4-832f-a73c-343d10875460__branch_34d98b4a", "chatgpt-691ab8fd-4aa4-832f-a73c-343d10875460", "chatgpt-691ab8fd-4aa4-832f-a73c-343d10875460__branch_4f411f04", "chatgpt-691ab8fd-4aa4-832f-a73c-343d10875460__branch_9bcbb6a4", "chatgpt-691ab8fd-4aa4-832f-a73c-343d10875460__branch_39137421", "chatgpt-691d611d-0d88-8320-94e5-84fdd2fb5671", "chatgpt-691d62da-2220-8320-8be4-239fdaee32be", "chatgpt-691d91c8-41e0-8321-a1c4-c9c17b28d74b", "chatgpt-69d2286d-2698-8321-8f58-4117410f4038", "chatgpt-69d25980-db40-8323-8568-2fc8348de90d", "claude-4cb76313-c69a-4a9a-a06a-cbde2b70e7c3", "claude-c8767eb9-0abf-4fc4-9c4f-cf7c51d4461d", "gemini-gemini-a93241e3f6ed6813"]
type: synthesis
domain: ai
tags: [local llm, ollama, lm studio, claude code, python, windows setup]
key_concepts: [Ollama, LM Studio, ask-local, Qwen 2.5, pip PATH]
revision_history:
  - 2026-05-22: promoted from aggregator
---

# Local AI Tooling — LM Studio, Ollama, and Claude Code Setup

## Summary
17 conversations troubleshooting and configuring local AI tools — LM Studio, Ollama, Claude Code plugin management, Python/Node.js environment setup on Windows. The cluster represents the infrastructure layer for running local LLMs and maintaining the AI development environment.

## Key Points
- Ollama is a valid alternative to LM Studio for the `ask-local` pattern: it exposes a local REST API at `http://localhost:11434`, supports Qwen, Llama, Gemma, and other models, and is simpler to configure than LM Studio for API-based integrations.
- LM Studio vs Ollama: LM Studio has a better GUI and model browser; Ollama is better for programmatic/API use, lighter on resources, easier to script. For `ask-local` style workflows, Ollama is the cleaner choice.
- LM Studio prompt templates: models require correct prompt templates (Alpaca, ChatML, Llama, etc.) for coherent output. Using the wrong template produces garbled responses — verify the template matches the model family.
- Python pip and Node.js on Windows: common environment issues (pip not recognised, Node not in PATH) solved by checking PATH configuration and using `py -m pip` instead of `pip` directly on Windows.
- Claude Code plugin removal: managing plugins in Claude Code requires using the settings interface or CLI commands — the conversation context suggests a specific plugin causing issues.

## Detail
The Ollama vs LM Studio conversation was prompted by a specific use case: replacing the LM Studio backend in the `ask-local` workflow (a tool that sends local files to a local LLM for analysis). Ollama's OpenAI-compatible API (`/api/chat`, `/api/generate`) makes the swap straightforward — change the base URL and model name, keep the same request structure.

The Windows environment troubleshooting is a recurring friction point. Python's `pip not recognised` error on Windows almost always means either Python wasn't added to PATH during installation, or you need `py -m pip install` instead of bare `pip`. Node.js PATH issues follow the same pattern — installer doesn't always update PATH for the current session.

## Related Conversations
- `chatgpt-2026-05-03` — Ollama vs LM Studio (API compatibility, ask-local swap)
- `chatgpt-2026-05-03` — LM Studio Prompt Template (template selection guide)
- `claude-2026-04-05` — Removing plugins from Claude Code
- `chatgpt-2026-04-05` — Python pip not recognized (Windows PATH fix)

## Open Questions
- Did you switch `ask-local` to Ollama? The conversation concluded it was feasible but no implementation confirmation.
- Current local model in use for `ask-local` — Qwen 2.5 was mentioned as a candidate.
