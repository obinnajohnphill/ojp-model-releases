<p align="center">
  <img src="assets/ojp-model-banner.png" alt="OJP Model — locally deployable intelligence by OJP Applications Ltd" width="100%">
</p>

# OJP Model

**OJP Model** is a locally deployable AI model customised and fine-tuned by [OJP Applications Ltd](https://ojpapps.com/). It combines language-model inference, adaptive reasoning, deterministic computation and native tool execution, with a focus on software engineering, enterprise architecture, cybersecurity, intelligent automation and scientific research.

OJP Model is built on the **Muse Glimmer 1.5** foundation model. It is not a foundation model trained from scratch. OJP Applications Ltd's contribution is the task-specific fine-tuning, runtime, tool protocol, reasoning policy, computational engine and evaluation work described in this repository.

The preserved public baseline is the experimental **OJP Model v0.3.0-RC3** MLX pre-release. The latest cross-platform CLI pre-release is **OJP Model v0.3.1-RC1**, which adds llama.cpp/GGUF command-line runners for macOS universal, Linux x86_64 and Windows x86_64 without changing the RC3 weights, configurations, benchmarks or licences.

> **Release classification:** experimental public pre-release. Not production-ready. Not comprehensively independently validated.

<p>
  <a href="https://github.com/obinnajohnphill/ojp-model-releases/releases/tag/v0.3.1-rc1"><img alt="Release" src="https://img.shields.io/badge/release-v0.3.1--rc1%20cross--platform%20pre--release-orange"></a>
  <a href="https://github.com/obinnajohnphill/ojp-model-releases/releases/tag/v0.3.0-rc3"><img alt="RC3 baseline" src="https://img.shields.io/badge/baseline-v0.3.0--rc3%20MLX-blue"></a>
  <img alt="Licence" src="https://img.shields.io/badge/licence-Apache%202.0-blue">
  <img alt="Foundation" src="https://img.shields.io/badge/foundation-Muse%20Glimmer%201.5-007bff">
  <img alt="Platform" src="https://img.shields.io/badge/platform-macOS%20%7C%20Linux%20%7C%20Windows%20CLI-00bfff">
</p>

**Quick links**

- Source code and development (private): [github.com/obinnajohnphill/ojp-model](https://github.com/obinnajohnphill/ojp-model)
- Official releases and downloads: [github.com/obinnajohnphill/ojp-model-releases](https://github.com/obinnajohnphill/ojp-model-releases)
- Company website: [ojpapps.com](https://ojpapps.com/)
- Initial release: [OJP Model v0.3.0-RC3 — Initial Public Release](https://github.com/obinnajohnphill/ojp-model-releases/releases/tag/v0.3.0-rc3)
- Latest cross-platform pre-release: [OJP Model v0.3.1-RC1 — Cross-Platform CLI Pre-Release](https://github.com/obinnajohnphill/ojp-model-releases/releases/tag/v0.3.1-rc1)

---

## New cross-platform CLI pre-release: v0.3.1-RC1

The experimental **OJP Model v0.3.1-RC1** pre-release adds a cross-platform command-line runner (`ojp-model`) backed by a pinned llama.cpp/GGUF runtime for macOS universal (Apple Silicon + Intel), Linux x86_64 and Windows x86_64. It preserves the RC3 MLX adapter, fine-tuning configurations, benchmarks, research documents and licences unchanged. It is not production-approved and is not a desktop application.

**Release page:** <https://github.com/obinnajohnphill/ojp-model-releases/releases/tag/v0.3.1-rc1>

| Platform | Runtime asset | Minimum requirements | Verification status |
|---|---|---|---|
| macOS arm64 + x86_64 | `ojp-runtime-macos-universal.zip` | macOS 12+, Universal Mach-O, Metal on Apple Silicon; CPU or available acceleration on Intel | arm64 verified locally on Apple M3 Pro with Metal, CPU fallback and full 30B `IQ2_M`; x86_64 verified natively on GitHub `macos-15-intel` with tiny-model backend smoke, install, `doctor`, launcher and uninstall |
| Linux x86_64 | `ojp-runtime-linux-x86_64.zip` | Ubuntu 22.04/24.04 or compatible, x86-64-v3 CPU (AVX2/FMA/F16C/BMI2) | Built natively on Ubuntu 22.04 with tiny-model runtime smoke and `doctor`; runtime smoke, CLI, install/`doctor`/uninstall verified natively on Ubuntu 24.04 |
| Windows x86_64 | `ojp-runtime-windows-x86_64.zip` | Windows 10/11 x86_64, x86-64-v3 CPU, PowerShell or CMD | Built natively on `windows-latest` with tiny-model runtime smoke, install/uninstall, `doctor` and CMD/PowerShell launcher tests |

Release assets include the three runtime archives, the sanitised public source/CLI package (`ojp-model-v0.3.1-rc1-public.zip`), `RELEASE_MANIFEST.json`, `MODEL_CARD.md`, `LICENSE`, `THIRD_PARTY_NOTICES.md`, `ojp-model-banner.png` and `SHA256SUMS`. Foundation weights are **not** bundled: `ojp-model download iq2_m` downloads the pinned ~9.2 GiB GGUF from `mradermacher/Muse-Glimmer-1.5-30B-i1-GGUF` and verifies its size and SHA-256 before use. Only `IQ2_M` has full 30B inference evidence (local Apple M3 Pro, macOS arm64 Metal: ~71 prompt tokens/s, ~9.3 generation tokens/s); other pinned quantisations are download-verifiable only. The free CI hosts (macOS x86_64, Ubuntu 22.04/24.04 and Windows x86_64) verify runtime transport with a pinned ~19 MB tiny GGUF model plus CPU fallback, not the 30B weights. Windows ARM64, Linux ARM64, CUDA and Vulkan are not built or verified.

Quick start after verifying `SHA256SUMS` and extracting the public package and platform runtime archive:

```sh
python3.12 scripts/ojp_install.py install --runtime-archive /path/to/ojp-runtime-<platform>.zip
export PATH="$HOME/.local/share/ojp-model/bin:$PATH"   # PowerShell/CMD on Windows
ojp-model --version
ojp-model doctor
ojp-model download iq2_m
ojp-model ask "In one sentence, what is OJP Model?"
ojp-model ask --reasoning high --tools always "Calculate 17 * 23"
ojp-model chat
ojp-model benchmark --runs 1 --max-tokens 64 --output benchmark.json
ojp-model smoke
```

See [docs/CROSS_PLATFORM_CLI.md](docs/CROSS_PLATFORM_CLI.md), [INSTALLATION.md](INSTALLATION.md) and [COMPATIBILITY.md](COMPATIBILITY.md) for the full CLI reference, configuration/environment variables, Unicode-path handling, installation and clean uninstall. The RC3 MLX baseline documentation below remains unchanged and v0.4.0 research remains unreleased.

---

## Project overview

OJP Model v0.3.0-RC3 is the first public, experimental release. It packages a verified rank-4 LoRA adapter, an Apple MLX inference runtime, a British English chat template and system prompt, a deterministic computational engine, an adaptive reasoning policy and a native tool-calling protocol called ATEM.

The release is deliberately narrow. It is intended for local research, evaluation and developer feedback on Apple Silicon. It is not a production service, an autonomous agent platform or a general-purpose benchmark leader. The evaluation evidence is small-scale internal engineering evidence; it should not be read as a comprehensive claim about general intelligence, security or fitness for consequential decisions.

The model and runtime are distributed under the Apache License 2.0, with the upstream Muse Glimmer 1.5 licence and usage policy preserved. Foundation weights are **not** bundled. The installer retrieves the required quantised foundation checkpoint from its authorised upstream source on Hugging Face.

### Release at a glance

| Item | Detail |
|---|---|
| Release | OJP Model v0.3.0-RC3 |
| Classification | Experimental public pre-release |
| Developer and customisation organisation | OJP Applications Ltd |
| Foundation | Muse Glimmer 1.5 (30B dense text backbone) |
| Foundation quantisation | Community oQe mixed-precision MLX checkpoint, approximately 9.23 GiB |
| Customisation | Quantised LoRA, rank 4, one adapted layer, 503,808 parameters |
| Inference platform | Apple Silicon, MLX / MLX-LM |
| Default language | British English (`en-GB`) |
| Native tool protocol | ATEM, 6 registered tools, sequential execution |
| Adaptive reasoning | `auto`, `low`, `medium`, `high`, `xhigh` |
| Licence | Apache 2.0 with upstream notices |
| Additional cost to reproduce | £0.00 using existing local hardware |

### What is included

- Verified RC3 LoRA adapter (`adapters/ojp-model-v0.3.0-rc1/adapters.safetensors`).
- Adapter configuration and training provenance.
- Verified MLX inference runtime (`scripts/ojp_runtime_rc3_optimised.py`).
- Deterministic computational engine (`scripts/ojp_compute.py`).
- Native tool registry and ATEM protocol parser (`scripts/ojp_tool_registry.py`, `scripts/ojp_atem.py`).
- Adaptive reasoning and tool-availability policies (`scripts/ojp_reasoning.py`, `scripts/ojp_tool_policy.py`).
- Chat template and system prompt (`configs/`).
- Installation, verification and foundation-download scripts.
- Pinned dependency manifest and verified-environment record.
- Internal benchmark evidence (`benchmarks/`).
- Model card, release notes, licence and upstream notices.
- SHA-256 checksum manifests.

### What is not included

- Foundation weights. These must be obtained from the authorised upstream repository.
- Training datasets. These remain private pending redistribution review.
- v0.4.0 research checkpoints, datasets or evaluation traces.
- The earlier Ollama builds (`ojp-model:0.2.0` and related tags). Those contain the earlier customised quantised foundation, not the RC3 LoRA adapter.
- A production API server. The RC3 release is a local CLI and Python runtime. An experimental loopback API exists in the private development tree but is not part of this release.
- GGUF conversion or merged model weights. Neither has been completed or verified for RC3.

---

## Model architecture

OJP Model is a layered system rather than a single weight file.

```text
User request
    |
    v
[ Adaptive reasoning policy ] ---> selects low / medium / high / xhigh
    |
    v
[ Tool availability policy ] ---> enables or disables the computational registry
    |
    +--> [ Deterministic fast path ] ---> exact arithmetic / string routes
    |
    v
[ OJP Model v0.3.0-RC3 ]
    |   Muse Glimmer 1.5 30B foundation (quantised oQe MLX checkpoint)
    |   + rank-4 LoRA adapter on layer 51 (503,808 parameters, strength 0.25)
    |   + British English chat template and system prompt
    |
    v
[ ATEM native tool protocol ] ---> parse calls, validate arguments, execute
    |
    v
[ Local tool registry ] ---> calculate, percentage, string, counting, case
    |
    v
Final response or escalated reasoning retry
```

### Foundation model

- **Upstream foundation:** [Meta Muse Glimmer 1.5 30B](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B).
- **Quantised checkpoint used:** [PokeBench/Muse-Glimmer-1.5-30B-oQe-9.2G-MLX](https://huggingface.co/PokeBench/Muse-Glimmer-1.5-30B-oQe-9.2G-MLX).
- **Text parameters:** 27,854,781,000 in the manifest.
- **Quantisation:** community oQe imatrix-weighted least-squares mixed-precision MLX quantisation, approximately 9.23 GiB on disk. The vision encoder is stripped in the text checkpoint.
- **Licence:** Apache 2.0, with the Muse Glimmer usage policy.
- **Attribution:** OJP Applications Ltd did not create the foundation model or the community quantisation. See [Upstream acknowledgements](#upstream-acknowledgements).

### OJP customisation

- **Method:** quantised LoRA fine-tuning with Apple MLX.
- **Adapter:** rank 4, one adapted layer (layer 51), 8 attention and MLP projection modules, 16 tensors.
- **Trainable parameters:** 503,808.
- **Training schedule:** 500 iterations; checkpoint 100 selected.
- **Inference strength:** 0.25, giving an effective LoRA scale of 2.0 in the RC3 runtime.
- **Training data:** OJP-authored synthetic and template-based instruction data, not redistributed in this release. Redistribution review of the data remains open.
- **Runtime:** Apple MLX 0.33.0 and MLX-LM 0.32.2, Python 3.12.

For full parameter, quantisation and training details, see [MODEL_CARD.md](MODEL_CARD.md).

---

## Key capabilities

- **Local language-model inference** on Apple Silicon using MLX.
- **British English by default**, while respecting explicit user requests for other variants or languages.
- **Adaptive reasoning** that selects a reasoning effort from the request and escalates on incomplete or malformed generations.
- **Deterministic computational fast paths** for narrowly defined arithmetic and string requests.
- **Native tool calling** through the ATEM protocol with validated JSON arguments.
- **Sequential tool execution** across multiple rounds, capped at 5 rounds and 8 tool calls.
- **Six registered local tools** with strict schemas and argument limits.
- **Transparent identity and foundation disclosure** in the system prompt and runtime.
- **Reproducible local installation** with pinned dependencies and SHA-256 verification.

---

## Specialist focus areas

OJP Model is positioned for technical work in:

- Software engineering and code reasoning.
- Enterprise architecture and integration patterns.
- Cybersecurity and secure design.
- Intelligent automation and workflow systems.
- Document analysis and structured extraction.
- Scientific and technical research assistance.
- Machine learning engineering.
- Self-healing and reliability-oriented systems.

These are focus areas, not guarantees. The RC3 evaluations cover a small internal sample and do not establish specialist competence across these domains.

---

## Native tool-calling architecture

OJP Model uses a compact native protocol called **ATEM**. The runtime supplies tool schemas to the model, parses native tool invocations, validates arguments against the registry, executes the tool locally and returns the result to the model for a final answer.

### Registered tools

| Tool | Purpose | Inputs |
|---|---|---|
| `calculate` | Evaluate a restricted arithmetic expression | `expression` |
| `calculate_percentage` | Calculate a percentage of a numeric value | `percentage`, `value` |
| `reverse_string` | Reverse a string by Unicode code point | `text` |
| `count_characters` | Count Unicode code points | `text` |
| `count_words` | Count whitespace-separated words | `text` |
| `convert_case` | Convert text to uppercase or lowercase | `text`, `mode` |

### Runtime controls

- Maximum rounds: 5.
- Maximum tool calls: 8.
- Argument limits and type validation are enforced before execution.
- Tool outputs are treated as data, not instructions.
- The deterministic fast path can answer narrow requests without invoking the language model.
- If tool parsing fails or generation is incomplete, the runtime can escalate the reasoning effort and retry.

Native tool calling was re-verified for this release with a four-prompt smoke suite. All four prompts passed and all five expected tool invocations succeeded. The prompts name the intended tool, so the suite is easier than open-ended tool selection; it is not an independent or adversarial evaluation. See [docs/BENCHMARKS.md](docs/BENCHMARKS.md).

---

## Adaptive reasoning

The reasoning policy supports `auto`, `low`, `medium`, `high` and `xhigh`. In `auto` mode the runtime uses explicit heuristics over the request:

- Long requests and complex technical keywords select `high`.
- Identity questions select `high`.
- Explicit simple requests select `low`.
- Other requests select `medium`.
- Incomplete or malformed generations can escalate one level at a time.

The adaptive reasoning evaluation passed 7/7 prompts. The adaptive configuration averaged 12.16 seconds against 18.88 seconds for fixed high reasoning, a 35.59% latency reduction on that small suite. These are internal measurements on one machine, not a general claim about reasoning quality or speed.

---

## Deterministic computational engine

The computational engine provides exact, bounded operations without executing arbitrary code:

- Restricted arithmetic expressions parsed with Python's AST and an explicit operator allow-list.
- Numeric limits, expression-length limits and complexity limits.
- String reversal, character counting and word counting.
- Percentage calculation and case conversion.
- Strict type validation for tool arguments.

The engine passed 217/217 internal checks. It is deterministic and does not require the model to be loaded for direct fast-path requests.

---

## Hardware requirements

| Requirement | Detail |
|---|---|
| Platform | macOS on Apple Silicon (arm64) |
| Inference framework | Apple MLX 0.33.0 and MLX-LM 0.32.2 |
| Python | 3.12 |
| Disk | Approximately 10 GiB for the foundation checkpoint, plus the package and environment |
| Memory | 18 GiB unified memory recommended; 16 GiB systems may work with memory pressure |
| Development machine | Apple M3 Pro, 18 GiB unified memory |
| GPU / CUDA | Not supported by this release |
| Linux / Windows | Not supported by this release |

The quantised foundation is approximately 9.23 GiB. Loading it plus inference buffers can trigger memory pressure when other applications are active. Close other model servers and heavy applications before running inference. The RC3 CLI does not enforce an external memory guard.

---

## Installation

### Option 1: install from the release archive

Download the latest archive and checksums from the [v0.3.0-rc3 release](https://github.com/obinnajohnphill/ojp-model-releases/releases/tag/v0.3.0-rc3):

```bash
mkdir -p ~/ojp-model && cd ~/ojp-model
curl -L -O https://github.com/obinnajohnphill/ojp-model-releases/releases/download/v0.3.0-rc3/ojp-model-v0.3.0-rc3-public.zip
curl -L -O https://github.com/obinnajohnphill/ojp-model-releases/releases/download/v0.3.0-rc3/SHA256SUMS
shasum -a 256 -c SHA256SUMS
unzip ojp-model-v0.3.0-rc3-public.zip
cd ojp-model-v0.3.0-rc3
```

### Option 2: clone this repository

```bash
git clone https://github.com/obinnajohnphill/ojp-model-releases.git
cd ojp-model-releases
```

The release archive contains the adapter weights. The Git repository contains the source, documentation, configuration and scripts; the adapter weights and archive are release assets. Running `./scripts/install.sh` from a clone downloads and verifies the adapter assets from the official release automatically.

### Install the runtime and foundation checkpoint

```bash
chmod +x scripts/install.sh scripts/verify.sh scripts/download_foundation.sh scripts/download_adapter.sh
./scripts/install.sh
```

The installer:

1. Checks for macOS on Apple Silicon and Python 3.12.
2. Creates a local `.venv` if one is not already active.
3. Installs the pinned direct dependencies from `requirements.txt`.
4. Downloads the authorised quantised foundation checkpoint from Hugging Face into `training/checkpoints/muse-glimmer-oqe`.
5. Verifies the foundation files against `BASE.sha256`.
6. Verifies the release files against `SHA256SUMS`.
7. Runs the deterministic engine, registry and parser tests.

To install dependencies only, or to reuse an existing foundation copy, pass `--skip-foundation` and set `OJP_FOUNDATION_PATH`:

```bash
OJP_FOUNDATION_PATH=/path/to/Muse-Glimmer-1.5-30B-oQe-9.2G-MLX ./scripts/install.sh --skip-foundation
```

The foundation checkpoint is not bundled in this repository. Downloading it from its upstream Hugging Face repository is subject to the upstream licence and usage policy.

### Verify an installation

```bash
./scripts/verify.sh
```

This verifies the release file checksums, the foundation checksums (if present), Python compilation and the deterministic tests. It does not run a full language-model generation.

### Run a first generation

```bash
.venv/bin/python scripts/ojp_runtime_rc3_optimised.py "Calculate 4 * 7" --max-tokens 96 --diagnostics
```

The first load takes time and memory. The diagnostic output includes the reasoning policy, tool policy, tool calls, generation tokens and elapsed seconds.

---

## Quick-start examples

### Deterministic fast path

```bash
.venv/bin/python scripts/ojp_runtime_rc3_optimised.py \
  "Calculate 17 multiplied by 23. Return only the number."
```

### Native tool calling

```bash
.venv/bin/python scripts/ojp_runtime_rc3_optimised.py \
  "Use the calculate tool to compute 17 * 23. Return only the resulting number." \
  --reasoning low --max-tokens 256 --diagnostics
```

### British English

```bash
.venv/bin/python scripts/ojp_runtime_rc3_optimised.py \
  "Return only the British spelling of optimization." --diagnostics
```

### Disable tools for a pure language response

```bash
.venv/bin/python scripts/ojp_runtime_rc3_optimised.py \
  "Explain how MAPE-K supports self-healing systems." \
  --no-tools --reasoning medium --max-tokens 512
```

### Disable the deterministic shortcut

```bash
.venv/bin/python scripts/ojp_runtime_rc3_optimised.py \
  "Calculate 4 * 7" --no-fast-path --max-tokens 256 --diagnostics
```

---

## Python usage

The runtime modules are intentionally small and dependency-light. The example below loads the RC3 adapter, asks a question and prints the structured result.

```python
from scripts.ojp_inference import load_ojp
from scripts.ojp_runtime_rc3_optimised import ask_rc3

model, tokenizer = load_ojp("rc1", 0.25)

result = ask_rc3(
    model,
    tokenizer,
    "Use the calculate tool to compute 17 * 23. Return only the resulting number.",
    reasoning="low",
    max_tokens=256,
    fast_path=False,
    enable_tools=True,
)

print(result["answer"])
print(result["tool_calls"])
print(result["seconds"])
```

If you run the snippet from outside the repository root, add the repository root to `PYTHONPATH` or use the installed package layout. The runtime resolves the foundation checkpoint at `training/checkpoints/muse-glimmer-oqe`, the adapter at `adapters/ojp-model-v0.3.0-rc1` and the chat template at `configs/ojp-chat-template.jinja` relative to the repository root.

### Direct deterministic use

```python
from scripts.ojp_compute import evaluate_expression, reverse_string

assert evaluate_expression("17 * 23") == 391
assert reverse_string("OJP") == "PJO"
```

### Direct tool use

```python
from scripts.ojp_tool_registry import execute_tool

result = execute_tool("calculate", {"expression": "17 * 23"})
assert result["ok"] is True
assert result["result"] == 391
```

---

## Local inference instructions

The RC3 runtime is the CLI entry point:

```bash
.venv/bin/python scripts/ojp_runtime_rc3_optimised.py "<prompt>" [options]
```

| Option | Values | Default | Purpose |
|---|---|---|---|
| `--reasoning` | `auto`, `low`, `medium`, `high`, `xhigh` | `auto` | Reasoning effort policy |
| `--strength` | `0.0` to `1.0` | `0.25` | LoRA adapter strength |
| `--max-tokens` | `1` to `8192` | `2048` | Per-round token limit |
| `--no-fast-path` | flag | off | Disable the deterministic shortcut |
| `--no-tools` | flag | off | Disable the tool registry |
| `--diagnostics` | flag | off | Print the structured result as JSON |

The CLI exits with code 0 when a completed final response is produced and non-zero otherwise. It writes the final answer to standard output. Use `--diagnostics` when you need the full reasoning policy, tool trace, attempts and timing.

For reproducible comparisons, keep the prompt, reasoning level, adapter strength, token limits and tool setting identical. Do not compare runs made with different `--max-tokens` or `--reasoning` settings.

---

## API usage

The RC3 release does **not** ship a production HTTP API. The supported interface is the local CLI and the Python functions above.

An experimental loopback-only gateway exists in the private v0.4.0 development tree. It has been exercised with mocked tests and a small number of live smoke requests, but it is not part of this release, is not a production security boundary and should not be deployed as one. It will be documented and tested separately if it is promoted in a future release.

If you need a programmatic interface today, call `ask_rc3` from Python and wrap it in your own process boundary. Do not expose the model directly to untrusted networks.

---

## Benchmark results

The following results are **internal engineering evaluations with small sample sizes**. They are included to make the release auditable, not to claim general intelligence or comprehensive validation. All results are for OJP Model v0.3.0-RC3 on the development machine (Apple M3 Pro, 18 GiB unified memory) unless stated otherwise.

| Benchmark | Result | Notes |
|---|---:|---|
| Integrated capability evaluation | 20/20 | Identity, British English, reasoning, technical knowledge and instruction following; average 15.02 s |
| Deterministic computational engine | 217/217 | Exact arithmetic, string and validation checks |
| Tool registry validation | 24/24 | Six tools, schema and argument validation |
| ATEM parser validation | 14/14 | Native protocol parsing and error handling |
| Adaptive reasoning evaluation | 7/7 | Latency reduction 35.59% against fixed high reasoning |
| Native tool smoke tests | 4/4 | Four hand-written prompts, re-run for this release |
| Successful native tool invocations | 5/5 | One prompt required two sequential calls |
| Average integrated inference latency | 15.02 seconds | Integrated capability suite |
| Adaptive reasoning latency reduction | 35.59% | 18.88 s fixed high to 12.16 s adaptive |
| Release integrity | 21/21 | SHA-256 entries verified |

### What these numbers mean

- The integrated suite is small and internally authored. It covers basic identity, five British English spellings, four reasoning prompts, six technical questions and two instruction-following prompts.
- The deterministic and parser suites are exact checks of bounded code paths. They are strong evidence for those code paths, not for open-ended model behaviour.
- The native tool smoke suite is four prompts. Three required one tool call and one required two sequential calls. All four prompts name the intended tool, which makes selection easier than open-ended use.
- The adaptive reasoning comparison uses the same seven prompts under two configurations. The 35.59% reduction is a latency observation on one machine, not a general efficiency claim.
- The release integrity check confirms the 21 files in the RC3 baseline manifest. It does not validate the model's behaviour.

The v0.4.0 experiments are **ongoing research** and are not part of this release. They include layer-streamed low-memory training and evaluation, a standalone loopback API, specialist data review and small native-tool feasibility trials. Those results are incomplete and, in several cases, show regressions or strict-success rates below the project's own thresholds. See [docs/RESEARCH_v0.4.0.md](docs/RESEARCH_v0.4.0.md) and [docs/BENCHMARKS.md](docs/BENCHMARKS.md).

Full evidence files are in [`benchmarks/`](benchmarks/).

---

## Known limitations

- **Not independently validated.** The evaluation evidence is internal and small-scale. There is no independent comprehensive evaluation.
- **Not production-ready.** There has been no production security audit, threat model or operational hardening.
- **Limited adapter capacity.** The adapter is rank 4 on a single layer. It is a small behavioural customisation, not a broad capability upgrade.
- **Synthetic training data.** The training data is OJP-authored synthetic and template-based material. Redistribution review of the data remains open, and the data is not published.
- **Native tool calling is slow and narrow.** The fresh smoke suite averaged 56.95 seconds per prompt. Tool selection is heuristic and prompts that name the tool are easier than open-ended requests.
- **Heuristic reasoning selection.** The adaptive policy uses regular expressions and keyword rules, not a learned controller. It can choose the wrong effort level.
- **No model merging or GGUF.** Model merging, GGUF conversion and Ollama packaging of the RC3 adapter have not been completed or verified.
- **MLX only.** The release supports Apple Silicon with MLX. It does not provide CUDA, CPU-only or cross-platform inference.
- **Memory pressure.** The quantised foundation is approximately 9.23 GiB. Inference can cause memory pressure on 16 GiB machines or when other applications are active.
- **Prompt injection.** The runtime treats tool outputs as data and validates arguments, but ordinary language prompt injection remains possible. Do not give the model authority over consequential actions.
- **No production API.** The RC3 release is a CLI and Python runtime. The experimental loopback API is not part of this release.
- **Earlier Ollama builds are different.** The `ojp-model:0.2.0` and related local Ollama tags contain the earlier customised quantised foundation with a system prompt. They do not contain the RC3 LoRA adapter and must not be presented as RC3.
- **British English is a default, not a guarantee.** The model can still produce other variants, especially in code, quotations, identifiers or adversarial prompts.

---

## Development roadmap

The roadmap is directional. It does not promise dates or outcomes.

### v0.3.0-RC3 — initial public release (current)

- Publish the verified RC3 adapter and runtime as an experimental pre-release.
- Preserve the 21 verified baseline checksums.
- Provide reproducible installation and checksum verification.
- Collect developer feedback on local inference, tool calling and documentation.

### v0.4.0 — internal research (not released)

- Continue layer-by-layer weight streaming for low-memory training and evaluation.
- Complete memory-aware evaluation infrastructure and pressure guards.
- Review and, where permitted, curate specialist training data.
- Evaluate the standalone loopback API beyond mocked tests.
- Investigate native tool reliability and longer sequential traces.
- Improve evaluation coverage and regression testing.

v0.4.0 is not a public release. Its functional evaluation, redistribution review and release requirements remain incomplete.

### Towards v1.0.0

A v1.0.0 release would require, at minimum:

- Independent evaluation on defined capability and safety suites.
- A security review and documented threat model.
- Cleared redistribution rights for all distributed artefacts.
- Reproducible packaging, installation and checksum verification on clean machines.
- Documented performance and hardware requirements.
- A stable API and compatibility policy.
- Evidence that specialist improvements do not cause unexplained general regressions.

See [docs/ROADMAP.md](docs/ROADMAP.md) for more detail.

---

## Licence information

OJP Applications Ltd's contributions in this release — the adapter weights, runtime code, configuration, documentation and evaluation scripts — are licensed under the **Apache License 2.0**. See [LICENSE](LICENSE).

The upstream Muse Glimmer 1.5 foundation and the community oQe quantisation are also distributed under the Apache License 2.0. The upstream licence and usage policy are preserved in [`licenses/`](licenses/). The Muse Glimmer Usage Policy applies to use of the foundation and derivative models. Review both before use.

Foundation weights are not distributed in this repository. The installer downloads the authorised quantised checkpoint from Hugging Face. Your use of that checkpoint is subject to its upstream licence and usage policy.

See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) and [NOTICE.md](NOTICE.md) for attribution.

---

## Upstream acknowledgements

OJP Model would not exist without the work of others:

- **Meta** for the [Muse Glimmer 1.5 30B](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B) foundation model.
- **PokeBench** for the [oQe mixed-precision MLX quantisation](https://huggingface.co/PokeBench/Muse-Glimmer-1.5-30B-oQe-9.2G-MLX) used as the local foundation checkpoint.
- **Apple** for [MLX](https://github.com/ml-explore/mlx) and the MLX team for [MLX-LM](https://github.com/ml-explore/mlx-lm).
- **Hugging Face** for model hosting and the `huggingface_hub` tooling.
- The open-source Python community whose libraries make local evaluation and packaging possible.

OJP Applications Ltd thanks these projects and retains their licence and attribution notices. OJP Model is a customisation and fine-tune of the Muse Glimmer 1.5 foundation; it is not a foundation model trained entirely from scratch.

---

## Contributing

Contributions, bug reports and documentation corrections are welcome through the [release repository](https://github.com/obinnajohnphill/ojp-model-releases) and the [development repository](https://github.com/obinnajohnphill/ojp-model).

Please read [CONTRIBUTING.md](CONTRIBUTING.md) before opening an issue or pull request. In particular:

- Keep changes small and testable.
- Do not include datasets, credentials or third-party material with unresolved rights.
- Include evidence for benchmark or capability claims.
- Preserve the experimental and pre-release labelling.
- Follow British English in documentation.

---

## Security reporting

Do not open a public issue for a security vulnerability. Use GitHub's private vulnerability reporting on the release repository:

[Report a security vulnerability](https://github.com/obinnajohnphill/ojp-model-releases/security/advisories/new)

See [SECURITY.md](SECURITY.md) for scope, expectations and safe harbour. The RC3 release has not had a production security audit. Do not expose it to untrusted networks or give it authority over consequential actions.

---

## Citation

If you refer to this release in research or technical writing, please cite it as:

```bibtex
@software{ojpmodel2026rc3,
  author = {OJP Applications Ltd},
  title = {OJP Model v0.3.0-RC3: Initial Public Release},
  year = {2026},
  url = {https://github.com/obinnajohnphill/ojp-model-releases},
  note = {Experimental public pre-release. Foundation: Muse Glimmer 1.5.}
}
```

A [CITATION.cff](CITATION.cff) file is included for tooling that reads Citation File Format.

---

## OJP Applications Ltd

OJP Applications Ltd builds intelligent systems and secure software. OJP Model is an experimental local AI research and engineering release.

- Website: [https://ojpapps.com/](https://ojpapps.com/)
- Source and development (private): [https://github.com/obinnajohnphill/ojp-model](https://github.com/obinnajohnphill/ojp-model)
- Releases and downloads: [https://github.com/obinnajohnphill/ojp-model-releases](https://github.com/obinnajohnphill/ojp-model-releases)

**OJP Model v0.3.1-RC1 — Cross-Platform CLI Pre-Release.** Experimental. Not production-ready. Not comprehensively independently validated. The preserved RC3 MLX baseline is documented above and in the v0.3.0-RC3 release.
