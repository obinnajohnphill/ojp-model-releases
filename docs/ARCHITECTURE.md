# Architecture

## Cross-platform CLI architecture (v0.3.1-RC1)

v0.3.1-RC1 adds a cross-platform CLI layer without modifying the RC3 MLX runtime
or deterministic baseline modules:

```text
user prompt / config / OJP_* environment
  -> ojp_cli.py (argument parsing, config, reasoning/tool policy, JSON output)
    -> ojp_compute.py deterministic fast path (when eligible)
    -> ojp_backend.py LlamaServer lifecycle + loopback /v1/chat/completions
       -> bundled llama-server (pinned llama.cpp v1.2.0 build 13368)
          -> GGUF quantisation (muse-glimmer architecture, download-verified)
          -> OJP chat template via --jinja --chat-template-file
          -> tool calls parsed from ATEM/structured responses
    -> ojp_atem.py + ojp_tool_registry.py validated tool execution
    -> ojp_reasoning.py adaptive escalation / retry policy
```

- `scripts/ojp_models.py` validates the GGUF header/architecture, pinned size and
  SHA-256 sidecars, and stores persistent configuration under `OJP_HOME`.
- `scripts/ojp_platform.py` maps the host to `macos-universal`, `linux-x86_64` or
  `windows-x86_64`, discovers the runtime and validates its version metadata.
- `scripts/ojp_install.py` validates/extracts only the selected runtime archive,
  installs launchers, records `install.json` with per-file hashes, and preserves
  models/config/logs on upgrade/uninstall.
- `scripts/build_runtime.py` downloads and SHA-256-verifies the pinned llama.cpp
  source tarball, builds `llama-server` natively with pinned CMake flags, inspects
  Mach-O/ELF/PE architecture, runs `llama-server --version`, and stages
  `runtime/<platform-key>/` with `runtime.json`, `LICENSE` and `SHA256SUMS`.
- `scripts/package_release.py` creates deterministic runtime zips and the public
  source zip, writes `SHA256SUMS` and a packaged-asset manifest, and checks every
  asset is below GitHub's 2 GiB asset limit.
- Windows non-ASCII model/template paths are bridged through an ASCII 8.3 short
  path, hardlink/junction or copy in `ojp_backend.server_safe_path` because
  `llama-server` uses narrow C `argv`.

The RC3 MLX architecture below remains the preserved baseline.

# RC3 MLX architecture (preserved baseline)

This document describes the OJP Model v0.3.0-RC3 runtime as shipped. It is an experimental engineering architecture, not a production system design.

## 1. Overview

OJP Model is a layered runtime around a frozen, quantised Muse Glimmer 1.5 foundation. The runtime adds:

- A rank-4 LoRA adapter on layer 51.
- A British English chat template and system prompt.
- An adaptive reasoning policy.
- A tool-availability policy.
- A deterministic computational fast path.
- An ATEM native tool-calling protocol and six-tool registry.
- A CLI and Python API for local inference.

```text
┌──────────────────────────────────────────────────────────────┐
│ User request                                                 │
└───────────────────────────────┬──────────────────────────────┘
                                │
                                ▼
                 ┌──────────────────────────────┐
                 │ Reasoning policy             │
                 │ ojp_reasoning.py             │
                 │ auto / low / medium / high   │
                 │ / xhigh                      │
                 └──────────────┬───────────────┘
                                │
                                ▼
                 ┌──────────────────────────────┐
                 │ Tool availability policy     │
                 │ ojp_tool_policy.py           │
                 └──────────────┬───────────────┘
                                │
              ┌─────────────────┴──────────────────┐
              │                                    │
              ▼                                    ▼
   ┌──────────────────────┐            ┌──────────────────────┐
   │ Deterministic fast   │            │ Foundation language  │
   │ path                 │            │ model + LoRA adapter │
   │ ojp_compute.py       │            │ + chat template      │
   │ route_request()      │            │ ojp_inference.py     │
   └──────────┬───────────┘            └──────────┬───────────┘
              │ matched                           │ generated
              ▼                                   ▼
   ┌──────────────────────┐            ┌──────────────────────┐
   │ Exact computed result│            │ ATEM parser          │
   └──────────────────────┘            │ ojp_atem.py          │
                                       └──────────┬───────────┘
                                                  │
                          ┌───────────────────────┼───────────────────────┐
                          │                       │                       │
                          ▼                       ▼                       ▼
                 ┌────────────────┐    ┌────────────────────┐    ┌────────────────┐
                 │ Final answer   │    │ Tool invocation    │    │ Parse failure  │
                 └────────────────┘    │ ojp_tool_registry  │    └───────┬────────┘
                                       └─────────┬──────────┘            │
                                                 │ execute               │ escalate
                                                 ▼                       │
                                       ┌────────────────────┐            │
                                       │ Tool result message│            │
                                       └─────────┬──────────┘            │
                                                 │ next round            │
                                                 └───────────────────────┘
```

## 2. Components

### `scripts/ojp_inference.py`

- Loads the foundation checkpoint with `mlx_lm.load`.
- Loads the RC1 adapter from `adapters/ojp-model-v0.3.0-rc1`.
- Applies the adapter strength by scaling each `LoRALinear` module.
- Resolves the foundation at `training/checkpoints/muse-glimmer-oqe`.
- Reads the chat template and system prompt from `configs/`.
- Provides the lower-level `ask()` and `ask_with_tools()` functions.

### `scripts/ojp_reasoning.py`

- Defines reasoning levels `low`, `medium`, `high` and `xhigh` with strengths 8, 32, 256 and 512.
- Selects a level from explicit request or `auto` heuristics.
- Escalates one level on incomplete generation or protocol parse failure.
- `auto` rules: long requests and technical keywords select `high`; identity questions select `high`; explicit simple patterns select `low`; otherwise `medium`.

### `scripts/ojp_tool_policy.py`

- Decides whether the computational tool registry is offered for a request.
- Explicit explanation requests disable tools.
- Computational keywords, percentages, arithmetic expressions and explicit tool requests enable tools.
- Otherwise tools are disabled for direct inference.

### `scripts/ojp_compute.py`

- Restricted arithmetic expression evaluator using Python's AST and an explicit operator allow-list.
- Limits: expression length 256, complexity 64 AST nodes, numeric magnitude 10^100, non-finite numbers rejected.
- String operations: reverse, character count, word count.
- Percentage calculation.
- Narrow `route_request()` fast paths for exact prompt patterns.

### `scripts/ojp_tool_registry.py`

- Six tool definitions with JSON schemas, handlers, type checks and length/byte limits.
- Tool execution returns structured `{ok, tool, result}` or error objects.
- Tools: `calculate`, `calculate_percentage`, `reverse_string`, `count_characters`, `count_words`, `convert_case`.

### `scripts/ojp_atem.py`

- Parses the ATEM native message protocol.
- Recognises recipients `to=self`, `to=commentary`, `to=user` and tool recipients.
- Extracts `<atem:function_calls>` / `<atem:invoke>` / `<atem:parameter>` blocks.
- Validates tool names, arguments, duplicates, nested protocol content and trailing content.
- Rejects malformed protocol, control tokens and ambiguous final responses.

### `scripts/ojp_runtime_rc3_optimised.py`

- Main RC3 entry point.
- Applies reasoning and tool policies.
- Runs the deterministic fast path when matched.
- Generates turns with greedy sampling (`temperature=0`, seed 42).
- Parses each turn, executes tool calls, appends assistant and tool messages, and continues up to 5 rounds / 8 tool calls.
- Escalates reasoning on incomplete generation or parse failure in `auto` mode.
- Returns a structured result with answer, completion status, source, reasoning policy, tool policy, tool trace, attempts, generation tokens and elapsed seconds.

### `configs/ojp-chat-template.jinja`

- OJP chat template preserving the Muse Glimmer message structure.
- Supports reasoning effort, tool schemas and system messages.
- Avoids exposing internal reasoning in the final answer.

### `configs/system-prompt.txt`

- Identity and foundation disclosure.
- British English defaults and examples.
- Technical accuracy and specialist domains.
- Reasoning and verification guidance.
- Output discipline and honesty about limitations.

## 3. Request lifecycle

1. The CLI validates `--strength` (0–1) and `--max-tokens` (1–8192).
2. `load_ojp("rc1", strength)` loads the foundation, adapter, tokenizer, template and prompt.
3. `ask_rc3` selects reasoning and tool policies.
4. If the fast path is enabled and `route_request()` matches a narrow pattern, the computed answer is returned without generation.
5. Otherwise, the runtime builds a system + user message list and calls the model.
6. Each turn is parsed by the ATEM parser.
7. If the turn contains tool calls, the runtime validates and executes them, appends the assistant tool-call message and tool result messages, and generates another turn.
8. If the turn contains a final user answer, the result is returned.
9. If generation is incomplete or malformed and reasoning is `auto`, the effort escalates and a retry begins.
10. If the round, tool-call or token budget is exhausted, the result is returned with an error and the CLI exits non-zero.

## 4. Model and adapter layout

| Path | Role |
|---|---|
| `training/checkpoints/muse-glimmer-oqe/` | Local foundation checkpoint (not distributed) |
| `adapters/ojp-model-v0.3.0-rc1/adapters.safetensors` | RC1 rank-4 adapter |
| `adapters/ojp-model-v0.3.0-rc1/adapter_config.json` | Adapter training configuration |
| `configs/ojp-chat-template.jinja` | Chat template |
| `configs/system-prompt.txt` | System prompt |
| `scripts/ojp_*.py` | Runtime |
| `benchmarks/` | Verified RC3 evidence |

The adapter has 16 tensors across 8 modules in layer 51:

- `self_attn.q_proj`, `k_proj`, `v_proj`, `o_proj`, `gate_proj`
- `mlp.gate_proj`, `up_proj`, `down_proj`

Each module has rank-4 `lora_a` and `lora_b` tensors. The runtime multiplies the LoRA scale by the requested strength (0.25 by default).

## 5. Protocol grammar

A model turn is a sequence of messages:

```text
<|start|>assistant to=<recipient><|message|><content>
```

Recipients:

- `self`: internal reasoning.
- `commentary`: commentary to the user or log.
- `user`: final answer to the user.
- A tool name or `tool`: a tool invocation.

Tool invocations use:

```text
<atem:function_calls>
  <atem:invoke name="calculate">
    <atem:parameter name="expression">17 * 23</atem:parameter>
  </atem:invoke>
</atem:function_calls>
```

The parser validates tool names against the registry, checks argument names and types, rejects duplicates and nested protocol content, and rejects trailing content outside parameters.

## 6. Security boundaries

- The runtime is local. It does not open a network listener.
- The computational engine executes only bounded AST expressions and registered string operations. It does not execute arbitrary Python.
- Tool outputs are inserted as data messages. They are not trusted instructions.
- Prompt injection remains possible in ordinary language.
- There is no production authentication, authorisation, rate limiting or sandboxing in the RC3 CLI.
- The experimental loopback API in the private v0.4.0 tree is not part of this release.

## 7. Extension points

- Add a deterministic tool by defining its schema and handler in `ojp_tool_registry.py` and adding parser validation if needed.
- Adjust reasoning heuristics in `ojp_reasoning.py`, then re-run the adaptive reasoning evaluation.
- Add a new adapter variant by extending `ADAPTERS` in `ojp_inference.py` and documenting its verification.
- Add a new chat template only with a new version and checksum manifest; do not silently change the RC3 template.
- Any new capability must be verified against the RC3 baseline checks and documented in the model card.

## 8. Design constraints

- Keep the runtime small and readable.
- Keep dependencies pinned and minimal.
- Do not bundle foundation weights or datasets.
- Do not claim capabilities beyond the evaluated evidence.
- Preserve upstream attribution and the Muse Glimmer Usage Policy.
- Maintain the experimental pre-release classification until independent evaluation and security review are complete.
