---
id: 2026-05-22-ai-tools-claude-code-model-selection-workflow
title: AI Tools and Claude Code — Model Selection and Workflow Design
source:
  type: aggregator_promotion
  url: null
  ingested_at: 2026-05-22T09:12:21
aggregator_ref:
  promotion_id: 18
  source_type: cluster
  source_id: 22
  promoted_at: 2026-05-22T09:12:21.453237+00:00
  provider_breakdown:
    chatgpt: 13
    claude: 4
    gemini: 0
  conversation_ids: ["chatgpt-69899387-8778-8321-927d-b2fefb856239", "chatgpt-69899387-8778-8321-927d-b2fefb856239__branch_8bb012ac", "chatgpt-6989a764-0cb0-8321-8360-eab8d47ecc07", "chatgpt-69cd5276-e470-8321-8192-5f493a5f7263", "chatgpt-69d27589-7524-8322-95f1-bc8a41d8187c", "chatgpt-69d3f167-43ec-83a4-8c4e-392b47d0c817", "chatgpt-69e14e07-70c4-83e8-8456-653236786a3c", "chatgpt-69e31bee-1078-83e8-8c30-63f837d4c071", "chatgpt-69f752c6-18d4-83e8-9bd0-50eab284604a", "chatgpt-69f75a3d-0d2c-83e8-8ce8-664de1f8e56c", "chatgpt-69f76ec7-d090-83e8-86f1-29fc8b1da68f", "chatgpt-69f77713-71cc-83e8-8c49-668faddf07d8", "chatgpt-69f8f087-9398-83e8-b6e8-a1bbf42a2234", "claude-1e8f84e5-fe62-4092-8c0d-88e86c686837", "claude-47999e72-7c01-4e0c-9949-4c12c7f29322", "claude-7af29c92-db2f-49e4-b33d-16b4b6ea6fe4", "claude-c5d90750-6f89-4dcf-bf39-1ec929ac3ee0"]
type: synthesis
domain: ai
tags: [ai tools, local llm, claude code, model comparison, llm stack]
key_concepts: [Qwen 2.5, Llama 3.1, LM Studio, ask-local, ChatML]
revision_history:
  - 2026-05-22: promoted from aggregator
---

# AI Tools and Claude Code — Workflows and Model Comparisons

## Summary
17 conversations exploring AI tooling at a more strategic level: Qwen 2.5 alternatives, LM Studio prompt templating, Ollama setup, and building with Claude Code. This cluster captures thinking about which AI tools to use and why — model selection, local vs cloud, and tool configuration — as distinct from the operational troubleshooting in cluster:19.

## Key Points
- Qwen 2.5 alternatives evaluated: Llama 3.1 8B (better reasoning, larger context), Gemma 2 9B (Google, strong for instruction following), Mistral 7B (fast, good for code). For local use on consumer hardware, Qwen 2.5 7B and Llama 3.1 8B are the best current options as of May 2026.
- LM Studio prompt template selection: each model family needs its correct template — Qwen uses ChatML, Llama uses Llama 3 Instruct format, Gemma uses its own format. Wrong template = incoherent output even from a capable model.
- The broader pattern: you're building a personal AI stack that combines Claude (cloud, high reasoning) with a local model (via Ollama/LM Studio) for file-processing tasks that don't need cloud quality. The `ask-local` skill in Claude Code is the integration point.

## Detail
The Qwen 2.5 alternatives conversation was about finding a local model that handles longer documents better. Qwen 2.5 7B has a 128K context window but slower inference on consumer hardware. The tradeoff: Llama 3.1 8B has 128K context and better reasoning benchmarks but uses more VRAM; Mistral 7B is faster but shorter context (32K). For the `ask-local` use case (summarising logs, reading files), Llama 3.1 8B is the best upgrade from Qwen 2.5 7B if VRAM allows.

The Claude Code workflow conversations reveal how you think about AI-assisted development: Claude handles synthesis and reasoning, local models handle bulk file processing, and the architecture is explicitly designed to keep personal data out of cloud calls. This is a coherent privacy-first AI stack design.

## Related Conversations
- `chatgpt-2026-05-04` — Qwen 2.5 Alternatives (model comparison, local inference)
- `chatgpt-2026-05-03` — LM Studio Prompt Template (template-model matching)
- `chatgpt-2026-05-03` — Ollama vs LM Studio (runtime comparison)

## Open Questions
- Current local model in production use — Qwen 2.5 or the Llama 3.1 8B upgrade?
- The `ask-local` integration: is it running via LM Studio or Ollama currently?
