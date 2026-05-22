---
id: 2026-05-22-synthesis-ai-local-tooling-stack
title: Synthesis — AI Local Tooling Stack
source:
  type: original
  url: null
  ingested_at: 2026-05-22T12:00:00
type: synthesis
domain: ai
tags: [synthesis, local-ai, lm-studio, ollama, claude-code, model-selection]
key_concepts: [local inference, LM Studio, Ollama, ask-local, model selection]
revision_history:
  - 2026-05-22: created by /synthesize
---

# Synthesis — AI Local Tooling Stack

## Summary

Two notes document a local AI inference stack built for file processing and code tasks, and a third covers the cloud-side Claude Code workflow. Together they describe a hybrid setup: local inference via LM Studio or Ollama for file-heavy tasks, Claude Pro via Claude Code for reasoning-heavy tasks. The key unresolved question is which model and runtime is currently in production.

- [Local AI Tooling](2026-05-22-local-ai-tooling-lm-studio-ollama-setup.md): full evaluation of LM Studio (GUI, OpenAI-compatible API, easy model switching) vs Ollama (CLI, lower overhead, scripting-friendly); `ask-local` command wired to a local endpoint; Qwen 2.5 7B evaluated as primary model, Llama 3.1 8B as upgrade candidate
- [AI Tools and Claude Code](2026-05-22-ai-tools-claude-code-model-selection-workflow.md): Claude Code (Sonnet for reasoning, Haiku for speed, Opus for architecture) is the primary reasoning interface; local stack is a complement for tasks where passing file content into Claude's context is wasteful or slow
- The design principle is clear: local handles file reads/searches/inventories; Claude handles synthesis and judgment — this matches the CLAUDE.md delegation policy currently in effect
- [Deep Learning Architecture](2026-05-22-deep-learning-architecture-evolution-perceptron-to-transformer.md): theoretical grounding covers the Transformer architecture underlying all these models; SSMs (Mamba) as the next frontier are flagged but not studied

## Integrated View

The local stack is architecturally sound. The unresolved production question (which model, which runtime) is the only blocking gap. Ollama is the stronger long-term choice for scripted workflows — OpenAI-compatible API, lower memory overhead, easier to run headless. Qwen 2.5 7B is well-suited for file-processing tasks; Llama 3.1 8B adds reasoning quality at the cost of RAM. Neither decision is made in the notes.

The deeper gap is that the local inference stack and the MCP/A2A agent protocol study (in career notes) are never connected. As AI PM work requires understanding agentic systems, bridging local inference to agent orchestration is a meaningful next study area.

## Open Questions
- Which model is currently serving `ask-local` — Qwen 2.5 7B or Llama 3.1 8B?
- Which runtime is active — LM Studio or Ollama?
- Has the local stack been used for Second Brain operations (file processing, note summarisation)?
- What is the hardware ceiling (RAM) — does Llama 3.1 8B run comfortably?
- Has any SSM/Mamba study happened since April 2026?
