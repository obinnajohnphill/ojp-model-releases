## Cross-platform CLI architecture (v0.3.2-rc1)

v0.3.2-rc1 extends the cross-platform CLI layer without modifying the RC3 MLX
runtime or deterministic baseline modules. It adds CPU runtime variants and CPU
feature selection, GPU backend discovery/fallback hooks, memory profiles,
streaming transport, a benchmark/reliability suite and security regression
coverage:

```text
user prompt / config / OJP_* environment
  -> ojp_cli.py (argument parsing, profile/config, reasoning/tool policy, streaming/JSON output)
    -> ojp_cpu.py CPU feature detection + runtime variant selection (baseline -> avx512)
    -> ojp_gpu.py --list-devices / vendor GPU discovery + CPU fallback
    -> ojp_compute.py deterministic fast path (when eligible)
    -> ojp_backend.py LlamaServer lifecycle + loopback /v1/chat/completions or SSE stream
       -> selected runtime variant (pinned llama.cpp v1.2.0 build 13368)
          -> GGUF quantisation (muse-glimmer architecture, download-verified)
          -> OJP chat template via --jinja --chat-template-file
          -> reasoning/chat/tool rounds; usage/timings/peak-memory capture
    -> ojp_atem.py + ojp_tool_registry.py validated deterministic tool execution
    -> ojp_reasoning.py adaptive escalation / retry policy
```

Runtime metadata (`runtime.json`) records a map of variants with binary path,
format, architecture, required CPU features and backend (`cpu`, `metal`, `cuda`,
`vulkan`, `rocm`, `sycl`). The installer validates every bundled variant and
records it in `install.json`. At launch `ojp_platform.py` selects the highest
compatible x86-64 variant (or the macOS universal binary), prefers a GPU backend
variant only when `llama-server --list-devices` actually reports an accelerator,
and falls back to a compatible CPU variant when GPU startup fails. Unsupported
CPU requirements fail before execution with a diagnostic instead of causing an
illegal-instruction crash.

Memory profiles are additive defaults (explicit config/env/CLI values win):
`low-memory` (2048 context, small batches, q4_0 K/V cache), `balanced` (8192
context, f16 K/V), `performance` (16384 context, larger batches) and `gpu`
(offload-oriented defaults). `--profile`, `OJP_PROFILE`, `--batch-size`,
`--ubatch-size`, `--cache-type-k/v`, `--mmap/--no-mmap`, `--mlock`,
`--flash-attn`, `--backend` and `OJP_CPU_VARIANT` are supported.

`scripts/build_runtime.py` supports `--cpu-variant` (`baseline`, `x86-64-v2`,
`avx`, `x86-64-v3`, `avx512`; `universal` on macOS), `--variant-name` to add
variants to an existing runtime, and `--backend` (`cpu`, `metal`, `cuda`,
`vulkan`). `scripts/assemble_runtime_variants.py` registers previously built
binaries (for example the verified v0.3.1 x86-64-v3 binary) alongside newly
built baseline/v2 variants. `scripts/benchmark_matrix.py` runs the actual 30B
GGUF through multi-turn, streaming, invalid-input recovery and prompt-category
checks with host/GPU/load/time-to-first-token/RSS telemetry. This is internal
engineering infrastructure; GPU and native Windows/Linux 30B verification
remain hardware-dependent as recorded in `COMPATIBILITY.md`.

The v0.3.1 baseline architecture remains as follows:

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

# RC3 MLX architecture


OJP Model RC3 is a local inference stack built around an unfused LoRA adapter and
deterministic tooling. The foundation checkpoint is loaded directly by MLX-LM; no
weight merging, requantisation or conversion is performed.

## Component map

| Component | File | Responsibility |
|---|---|---|
| Entry point / runtime | `scripts/ojp_runtime_rc3_optimised.py` | Loads the RC3 profile, selects reasoning and tools, runs up to five tool rounds and enforces tool/round limits |
| Model loader | `scripts/ojp_inference.py` | Loads the local MLX base plus adapter and scales LoRA layers by runtime strength |
| Adaptive reasoning | `scripts/ojp_reasoning.py` | Maps prompt characteristics to low/medium/high/xhigh reasoning strengths and escalates on failed tool turns |
| Tool policy | `scripts/ojp_tool_policy.py` | Heuristically decides whether deterministic tools are relevant and narrows available tools |
| ATEM parser | `scripts/ojp_atem.py` | Parses and validates native tool-call protocol messages |
| Tool registry | `scripts/ojp_tool_registry.py` | Exposes six deterministic tools and executes validated calls |
| Compute engine | `scripts/ojp_compute.py` | Evaluates arithmetic expressions safely and routes exact computational requests |
| Chat template | `configs/ojp-chat-template.jinja` | OJP chat formatting for the Muse Glimmer template |
| System prompt | `configs/system-prompt.txt` | OJP identity, British English and behaviour guidance |
| Loopback API | `scripts/ojp_api.py` | Experimental OpenAI-compatible subset on loopback with local worker isolation |
| Parser helper | `scripts/glimmer_parser.py` | Experimental protocol/parser helper |
| Low-memory utility | `scripts/paged_glimmer.py` | Research layer-paging wrapper; not a production deployment path |

## Request flow

```text
user prompt
  → runtime (ojp_runtime_rc3_optimised.py)
    → reasoning selector (ojp_reasoning.py)
    → tool policy (ojp_tool_policy.py)
    → MLX generation with base + adapter at strength 0.25
    → ATEM parser (ojp_atem.py)
      → no tool call: return final answer
      → tool call: validate with registry (ojp_tool_registry.py)
        → deterministic execution (ojp_compute.py / string tools)
        → feed tool result back as data and continue
    → round limit (5) / tool-call limit (8) / token budget
```

The runtime disables tools for direct inference when the policy selects a direct
answer. When tools are enabled, tool outputs are treated as data and never as
instructions. The standalone API wraps the runtime in a disposable local worker,
serialises requests with an advisory lock and enforces request validation and
capacity checks.

## Tool set

The registered deterministic tools cover:

- exact arithmetic expression evaluation;
- string reversal;
- character counting;
- word counting;
- case conversion;
- text splitting.

Native tool calling is experimental. The four-prompt smoke suite is small and names
the intended tool; it does not establish robust automatic tool selection.

## Memory model

The quantised foundation is roughly 9.23 GiB on disk. Ordinary loading keeps the
base resident, and inference buffers can cause memory pressure on an 18 GiB host.
An experimental paged mode streams frozen layers from disk to reduce residency, at
the cost of substantial latency. The release guidance is to run one MLX job at a
time and avoid concurrent training, evaluation or inference.

## Standalone API boundary

`scripts/ojp_api.py` is a loopback-only experimental gateway. It provides health,
model discovery and a subset of chat completions with SSE streaming. It validates
message roles, body size, token limits, JSON response format and control markers,
but it is not a production security boundary and must not be publicly exposed.
