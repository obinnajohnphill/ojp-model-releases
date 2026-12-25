# OJP Model v0.3.2-rc1 — model card

## Cross-platform CLI pre-release note

**Release:** OJP Model v0.3.2-rc1 — Cross-platform hardware expansion pre-release  
**Tag:** `v0.3.2-rc1`  
**Status:** Experimental public pre-release. Not production-approved.  
**Source:** <https://github.com/obinnajohnphill/ojp-model>  
**Releases:** <https://github.com/obinnajohnphill/ojp-model-releases>  
**Company:** <https://ojpapps.com/>

v0.3.2-rc1 does not retrain, merge, requantise or replace any OJP weights. It
extends the cross-platform command-line runner (macOS universal, Linux x86_64 and
Windows x86_64) that runs standard GGUF conversions of the Muse Glimmer 1.5 30B
foundation through a pinned llama.cpp `v1.2.0` (build `13368`, commit
`7b923e60a`) runtime, reusing the RC3 deterministic compute engine, ATEM tool
protocol, adaptive reasoning and tool policy. It adds Linux CPU runtime variants
(baseline x86-64, x86-64-v2 and x86-64-v3/AVX2), automatic CPU feature detection
and incompatibility diagnostics, memory profiles, streaming responses,
multi-turn/recovery checks, a benchmark suite and an internal security
assessment. Foundation GGUF weights are **not bundled**; the CLI downloads pinned
upstream quantisations on demand and verifies size and SHA-256. The registry
includes nine pinned quantisations including upstream `Q6_K`; `Q8_0` is not
published upstream. `IQ2_M` has validated full 30B inference evidence on Apple
Silicon macOS; `IQ1_M` load/token generation was tested but failed OJP structured
response parsing (degraded quality, not recommended); other quantisations are
download-verification only as recorded in [docs/EVALUATION.md](docs/EVALUATION.md). Native Windows 10/11 and native Linux x86_64 30B
hardware verification, CUDA/Vulkan hardware testing, 16 GiB 30B `IQ2_M`
validation and ARM64 builds remain pending suitable hardware. Metal is verified
on Apple Silicon macOS arm64; CPU inference is available on all bundled runtimes.
The MLX adapter remains the RC3 baseline; no GGUF LoRA adapter or MLX-to-GGUF
adapter conversion is published or verified. Experimental pre-release only; not
production-approved.

The preserved RC3 model card follows for the baseline MLX adapter and runtime; no RC3 weights, configs, benchmarks or licences were changed.

---

# OJP Model — Model Card

**Model:** OJP Model v0.3.0-RC3  
**Release title:** OJP Model v0.3.0-RC3 — Initial Public Release  
**Release classification:** Experimental public pre-release  
**Developer and customisation organisation:** OJP Applications Ltd  
**Website:** [https://ojpapps.com/](https://ojpapps.com/)  
**Release date:** 22 December 2026  
**Licence:** Apache License 2.0, with upstream Muse Glimmer 1.5 notices and usage policy

> OJP Model is a locally deployable AI model customised and fine-tuned by OJP Applications Ltd, based on the Muse Glimmer 1.5 foundation model. It is not a foundation model trained from scratch, is not production-ready and has not been comprehensively independently validated.

---

## 1. Model identity

| Field | Value |
|---|---|
| Model name | OJP Model |
| Version | v0.3.0-RC3 |
| Developer | OJP Applications Ltd |
| Foundation | Muse Glimmer 1.5 |
| Foundation checkpoint used | `PokeBench/Muse-Glimmer-1.5-30B-oQe-9.2G-MLX` |
| Upstream foundation | `meta-models/Muse-Glimmer-1.5-30B` |
| Default language | British English (`en-GB`) |
| Inference framework | Apple MLX / MLX-LM |
| Native tool protocol | ATEM |
| Release status | Experimental public pre-release |
| Production approved | No |

OJP Applications Ltd's contribution is the task-specific fine-tuning, British English system prompt and chat configuration, adaptive reasoning policy, deterministic computational engine, ATEM tool protocol, local tool registry, inference runtime, evaluation work and release packaging. OJP Applications Ltd did not train the Muse Glimmer 1.5 foundation model and did not create the community oQe quantisation.

---

## 2. Foundation model

- **Foundation:** Meta Muse Glimmer 1.5 30B.
- **Upstream repository:** [https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B).
- **Architecture:** 30B dense text backbone with 52 layers. The community MLX text checkpoint strips the vision encoder and retains approximately 27.85 billion text parameters.
- **Foundation licence:** Apache License 2.0, with the Muse Glimmer Usage Policy.
- **Quantised checkpoint:** [https://huggingface.co/PokeBench/Muse-Glimmer-1.5-30B-oQe-9.2G-MLX](https://huggingface.co/PokeBench/Muse-Glimmer-1.5-30B-oQe-9.2G-MLX).
- **Quantisation attribution:** The oQe mixed-precision MLX quantisation was produced by PokeBench, not by OJP Applications Ltd.
- **Bundling:** Foundation weights are not redistributed in OJP Model release assets. The installer retrieves the authorised checkpoint from Hugging Face.

---

## 3. Model architecture

OJP Model is a layered runtime around the frozen quantised foundation:

1. **Foundation language model:** Muse Glimmer 1.5 30B, quantised to approximately 9.23 GiB with the oQe mixed-precision method.
2. **LoRA adapter:** rank 4, applied to layer 51 of the foundation, at inference strength 0.25.
3. **Chat configuration:** OJP chat template and British English system prompt.
4. **Adaptive reasoning policy:** selects `low`, `medium`, `high` or `xhigh` from the request, with escalation on incomplete or malformed generations.
5. **Tool availability policy:** decides whether the computational registry is offered for the request.
6. **Deterministic computational engine:** answers narrow arithmetic and string requests without invoking arbitrary code.
7. **Native tool layer:** ATEM protocol parser, tool registry, argument validation and execution.
8. **Runtime:** Apple MLX and MLX-LM on Apple Silicon.

```text
Request
  -> reasoning policy -> tool policy
  -> deterministic fast path (when matched)
  -> foundation + LoRA adapter + chat template
  -> ATEM tool parsing -> validated local tool execution
  -> final answer or reasoning escalation
```

---

## 4. Parameter count

| Component | Parameters |
|---|---:|
| Foundation text backbone | 27,854,781,000 |
| OJP LoRA adapter | 503,808 |
| Adapter trainable share | Approximately 0.0018% of the foundation text parameters |

The adapter contains 16 tensors across 8 projection modules in layer 51: attention `q_proj`, `k_proj`, `v_proj`, `o_proj` and `gate_proj`, and MLP `gate_proj`, `up_proj` and `down_proj`. Each module has a rank-4 `lora_a` and `lora_b` pair stored in float32.

---

## 5. Quantisation details

- **Quantised checkpoint:** `PokeBench/Muse-Glimmer-1.5-30B-oQe-9.2G-MLX`.
- **Method:** oQe imatrix-weighted least-squares mixed-precision MLX quantisation, derived from a Q8_0 reference with a 417-tensor, 24-chunk Q8_0 importance matrix.
- **Size:** Approximately 9.23 GiB on disk.
- **Reported bit allocation (PokeBench):** 107 × 8-bit tensors, 13 × 4-bit tensors, 181 × 3-bit tensors, 111 × 2-bit tensors at group size 128, and 6 × 2-bit tensors at group size 64.
- **Text-only:** the vision tower, adapter and projection are stripped from the MLX text checkpoint.
- **Quantisation licence:** Apache License 2.0, as stated in the upstream checkpoint repository.
- **OJP contribution to quantisation:** None. OJP Applications Ltd uses the community checkpoint as the local foundation for adapter inference.

Quantisation introduces approximation error. Benchmark results in this card are for the quantised foundation plus the OJP adapter, not for the unquantised Muse Glimmer 1.5 model.

---

## 6. Fine-tuning methodology

| Parameter | Value |
|---|---|
| Method | Quantised LoRA with Apple MLX |
| Base checkpoint | `training/checkpoints/muse-glimmer-oqe` (local copy of the PokeBench checkpoint) |
| Iterations | 500 |
| Selected checkpoint | 100 |
| Learning rate | 1 × 10⁻⁵ |
| Batch size | 1 |
| Gradient accumulation | 1 |
| Optimiser | Adam |
| LoRA rank | 4 |
| LoRA scale | 8.0 |
| LoRA dropout | 0.0 |
| Adapted layers | 1 (layer 51) |
| Maximum sequence length | 512 |
| Seed | 42 |
| Mask prompt | Yes |
| Gradient checkpointing | Yes |
| Inference adapter strength | 0.25 |
| Effective LoRA scale at inference | 2.0 |

Checkpoint 100 was selected after comparative evaluation of checkpoints 50, 100, 150 and 500. Later checkpoints showed deteriorating validation performance consistent with overfitting. The separate rank-8 adapter experiment from v0.4.0 is not part of this release.

The adapter is an MLX-LM adapter, not a PEFT-format adapter. It is loaded with `mlx_lm.load(..., adapter_path=...)` and scaled by the OJP runtime.

---

## 7. Adapter configuration

| Field | Value |
|---|---|
| Adapter path | `adapters/ojp-model-v0.3.0-rc1` |
| Adapter file | `adapters.safetensors` |
| Tensor count | 16 |
| Parameter count | 503,808 |
| Rank | 4 |
| Adapted layer | `model.layers.51` |
| Modules | `self_attn.{q,k,v,o,gate}_proj`, `mlp.{gate,up,down}_proj` |
| Storage dtype | float32 |
| Runtime strength | 0.25 |
| SHA-256 (adapter) | `6b86168bb8396cfa1f8798d0f9324f75906c012d473a44d9a26a32f991e40d0a` |
| SHA-256 (config) | `2d6470445e4d0ae3c3f6d3c11ce865c7af72dc3df40f39220083747a8515a612` |

The adapter configuration file records the original training parameters for reproducibility. It is not a PEFT `adapter_config.json`; it is the MLX-LM training configuration consumed by the runtime.

---

## 8. Intended use

OJP Model is intended for:

- Local research and experimentation with small LoRA customisation on Apple Silicon.
- Evaluation of local language-model inference, adaptive reasoning and native tool execution.
- Developer feedback on the OJP runtime, ATEM protocol and deterministic computational engine.
- Technical exploration in software engineering, enterprise architecture, cybersecurity, intelligent automation, document analysis, scientific research and self-healing systems.
- Reproducible engineering benchmarks and educational use.

The model is intended to be used locally by people who can evaluate its outputs and who understand its experimental status. It is a research and engineering artefact, not a product with a service-level agreement.

---

## 9. Unsupported use cases

Do not use OJP Model for:

- Production, safety-critical, regulated or consequential decisions without independent validation and human oversight.
- Medical, legal, financial, employment, housing, credit or other high-stakes advice.
- Autonomous actions on real systems, infrastructure or data without human approval and a separate security boundary.
- Processing personal, confidential or sensitive data without an appropriate lawful basis, security review and data protection assessment.
- Surveillance, profiling, biometric identification or inference about individuals.
- Generating malware, exploiting vulnerabilities, bypassing access controls or conducting unlawful activity.
- Creating disinformation, impersonating people or misrepresenting AI-generated content as human-generated.
- Any use prohibited by the Muse Glimmer Usage Policy or applicable law.
- Presenting the model as a foundation model trained entirely from scratch, as v1.0.0, as production-ready or as comprehensively independently validated.
- Presenting the earlier `ojp-model:0.2.0` Ollama build as containing the RC3 adapter. It does not.

The model has not been evaluated for safety in adversarial, high-stakes or production settings. Refusal behaviour is not guaranteed.

---

## 10. Training data description

The RC3 adapter was trained on a synthetic, template-based instruction corpus generated by OJP Applications Ltd.

| Split | Examples |
|---|---:|
| Training | 500 |
| Validation | 100 |
| Held-out test | 100 |
| Total | 700 |

Training categories, with training counts:

| Category | Training examples |
|---|---:|
| Software engineering | 100 |
| Instruction following | 75 |
| Identity and transparency | 50 |
| Cybersecurity | 50 |
| Enterprise architecture | 50 |
| Intelligent automation | 50 |
| Machine learning and self-healing | 50 |
| Scientific research | 25 |
| Document analysis | 25 |
| British English | 25 |

The corpus is synthetic and template-based. Splits are separated by template family rather than by independently authored examples. It has not been independently human-validated or externally audited. Synthetic loss or perplexity improvements do not establish general reasoning or technical accuracy improvements.

The training data is **not distributed** in this release. Redistribution review remains open. No v0.4.0 specialist data, legacy specialist drafts, review registers or evaluation traces are included in the RC3 release.

---

## 11. Evaluation methodology

The RC3 evaluation evidence combines:

- **Deterministic unit tests:** exact checks of the computational engine (217 checks), tool registry (24 checks), ATEM parser (14 checks) and scripted protocol replay.
- **Integrated capability suite:** 20 internally authored prompts covering identity, British English, logical reasoning, technical knowledge and instruction following, scored by exact, contains, word, complexity or JSON rules.
- **Adaptive reasoning comparison:** the same 7 prompts run with fixed `high` reasoning and with `auto` adaptive reasoning.
- **Native tool smoke suite:** 4 prompts, 5 expected tool invocations, including one sequential two-tool prompt. Re-run for this release and recorded in `benchmarks/v0.3.0-rc3-native-smoke.json`.
- **Release integrity:** SHA-256 verification of the 21 files in the RC3 baseline manifest.
- **Predictive evaluation from the RC1 checkpoint selection:** validation and held-out loss and perplexity comparisons against the foundation and earlier checkpoints.

All tests ran on the development machine: Apple M3 Pro, 18 GiB unified memory, macOS, Python 3.12.7, MLX 0.33.0, MLX-LM 0.32.2 and Transformers 5.27.1. Generation used greedy sampling (`temperature=0`) and fixed seeds where the runtime sets one.

The evaluations are internal engineering evaluations with small sample sizes. They were not independently designed, administered or replicated. They cover a narrow set of prompts and do not establish general intelligence, comprehensive technical accuracy, safety, injection resistance or suitability for consequential decisions.

---

## 12. Benchmark results

### 12.1 Verified RC3 results

| Benchmark | Result | Notes |
|---|---:|---|
| Integrated capability evaluation | 20/20 | Internal 20-prompt suite; average 15.02 seconds |
| Deterministic computational engine | 217/217 | Exact unit checks |
| Tool registry validation | 24/24 | Six tools, argument and schema checks |
| ATEM parser validation | 14/14 | Protocol parsing and rejection checks |
| Adaptive reasoning evaluation | 7/7 | Same seven prompts in both configurations |
| Native tool smoke tests | 4/4 | Four hand-written prompts |
| Successful native tool invocations | 5/5 | One prompt required two sequential calls |
| Average integrated inference latency | 15.02 seconds | Integrated capability suite |
| Adaptive reasoning latency reduction | 35.59% | 18.88 seconds fixed high to 12.16 seconds adaptive |
| Release integrity | 21/21 | Baseline SHA-256 entries verified |

Additional detail:

- **Integrated suite categories:** identity 3/3, British English 5/5, reasoning 4/4, technical 6/6, instruction following 2/2.
- **Adaptive reasoning:** fixed high reasoning averaged 18.88 seconds; adaptive averaged 12.16 seconds. The reduction is a latency observation on seven prompts, not a general efficiency claim.
- **Native tool smoke suite:** calculate (`calculate`), reverse (`reverse_string`), count (`count_characters`) and sequential reverse-then-uppercase (`reverse_string` then `convert_case`). Average 56.95 seconds per prompt. All prompts name the intended tool, making them easier than open-ended tool selection.
- **Predictive evaluation:** the RC1 held-out test loss was 2.0064499378 (perplexity 7.4368690809) against the foundation's 3.4393525124 (perplexity 31.1667715344). This measures fit to the synthetic held-out corpus, not general capability.

### 12.2 What the results do not show

- They do not show general intelligence, comprehensive technical competence or safety.
- They do not show that the adapter improves general language quality; a small rank-4 adapter can regress capabilities outside its training distribution.
- They do not show independent replication.
- They do not cover long-context behaviour, multi-turn conversations, adversarial prompts, prompt injection, tool misuse or production load.
- The native tool smoke suite is four prompts, not a tool-calling benchmark.
- Latency figures depend on the machine, memory pressure, macOS state and model load time.

### 12.3 v0.4.0 research (not released)

The more recent v0.4.0 work is ongoing research and is not part of this release. It includes layer-by-layer weight streaming, memory-aware evaluation, a standalone loopback API, specialist review and small native-tool feasibility trials. Some experiments show incomplete results, strict-success rates below project thresholds or no incremental specialist gain. They are documented separately in [docs/RESEARCH_v0.4.0.md](docs/RESEARCH_v0.4.0.md). Do not treat them as RC3 evidence or as a released capability.

---

## 13. Hardware requirements

| Requirement | Detail |
|---|---|
| Platform | macOS on Apple Silicon (arm64) |
| Inference framework | Apple MLX 0.33.0 and MLX-LM 0.32.2 |
| Python | 3.12 |
| Disk | Approximately 10 GiB for the foundation checkpoint, plus package and environment |
| Memory | 18 GiB unified memory recommended; 16 GiB systems may work with memory pressure |
| Development machine | Apple M3 Pro, 18 GiB unified memory |
| GPU / CUDA | Not supported |
| Linux / Windows | Not supported |

The quantised foundation is approximately 9.23 GiB. Loading it plus inference buffers can trigger memory pressure when other applications are active. The RC3 CLI does not enforce an external memory guard. Close other model servers and heavy applications before running inference. The native tool smoke suite averaged 56.95 seconds per prompt on the development machine; this is not a real-time interactive experience.

---

## 14. Ethical considerations

- **Transparency:** OJP Model is a customisation of Muse Glimmer 1.5, not a from-scratch foundation model. The system prompt and documentation disclose the foundation and the developer.
- **High-stakes decisions:** the model is not validated for medical, legal, financial, employment, housing, credit or safety-critical decisions. Human oversight and independent verification are required.
- **Bias and fairness:** the synthetic training corpus reflects OJP's selected technical scenarios and templates. No systematic bias or fairness evaluation has been conducted. Outputs may reproduce biases from the foundation model or the training templates.
- **Data provenance:** the training data is synthetic and not distributed. Redistribution review remains open. The release does not include third-party datasets.
- **Environmental cost:** the release is designed for local consumer Apple Silicon hardware. Inference still consumes energy. The model was developed at zero additional cloud expenditure on existing hardware.
- **Misuse:** the model could be used to generate plausible technical text, including insecure code or misleading explanations. Users must verify outputs and comply with the Muse Glimmer Usage Policy.
- **Intellectual property:** upstream licences and attribution are preserved. Users must respect the Apache 2.0 licence and the Muse Glimmer Usage Policy.
- **Autonomy:** do not give the model authority over consequential actions. Tool execution is local and bounded, but prompt injection and incorrect tool use remain possible.

---

## 15. Security considerations

- **No production security audit.** The release has not undergone a threat model, penetration test or production hardening review.
- **Prompt injection.** The runtime treats tool outputs as data and validates arguments, but ordinary language prompt injection remains possible. Do not expose the model to untrusted networks or give it authority over consequential actions.
- **Tool execution.** The deterministic engine uses an AST allow-list and bounded expressions. It does not execute arbitrary code. The six registered tools are local and validate their arguments. This does not make the overall system safe against misuse or injection.
- **Local-only operation.** The RC3 runtime is a CLI and Python library. It does not open a network listener. The experimental loopback API in the private v0.4.0 tree is not part of this release.
- **Secrets.** Do not place credentials, private keys or confidential material in prompts, training data, logs or repositories. The release repository contains no credentials.
- **Supply chain.** Dependencies are pinned in `requirements.txt` and recorded in `verified-environment.txt`. Verify release checksums before running. Use a dedicated virtual environment.
- **Memory pressure.** Loading the foundation can cause memory pressure. Monitor the machine and close other applications. Do not run inference on a machine that is already under memory pressure.
- **Reporting.** Report vulnerabilities privately through GitHub Security Advisories on the release repository. Do not open public issues for security problems.

---

## 16. Known limitations

- Internal, small-sample evaluation only; no independent comprehensive evaluation.
- Not production-ready; no production security audit or operational hardening.
- Rank-4, single-layer adapter with limited capacity.
- Synthetic, template-based training data; no independent human validation; data not distributed and rights review open.
- Heuristic reasoning and tool-availability policies.
- Native tool calling is slow (56.95 seconds average in the smoke suite) and evaluated on four prompts.
- No model merging, GGUF conversion or Ollama packaging of the RC3 adapter.
- MLX-only, Apple Silicon-only.
- Memory pressure risk on 16 GiB machines.
- Prompt injection remains possible.
- No production API in this release.
- Earlier Ollama builds (`ojp-model:0.2.0` and related tags) do not contain the RC3 adapter and must not be presented as RC3.
- British English is a default behaviour, not a guarantee.
- Long-context, multi-turn, adversarial, fairness and safety evaluation remain incomplete.
- v0.4.0 research is incomplete and is not part of this release.

---

## 17. Licence and attribution

OJP Applications Ltd's contributions in this release — adapter weights, runtime code, configuration, documentation and evaluation scripts — are licensed under the Apache License 2.0. See [LICENSE](LICENSE).

Upstream:

- **Muse Glimmer 1.5 30B:** Meta, Apache License 2.0, with the Muse Glimmer Usage Policy.
- **oQe 9.2G MLX quantisation:** PokeBench, Apache License 2.0.
- **MLX and MLX-LM:** Apple, MIT licence.

The upstream licence and usage policy are preserved in [`licenses/`](licenses/). Foundation weights are not distributed in this repository. Use of the foundation checkpoint is subject to its upstream licence and usage policy.

See [NOTICE.md](NOTICE.md) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for full attribution.

---

## 18. Version history

| Version | Date | Status | Notes |
|---|---|---|---|
| v0.2.0 | December 2026 | Internal / earlier local build | Earlier customised quantised foundation with a system prompt; Ollama builds do not contain the RC3 adapter. |
| v0.3.0-alpha | December 2026 | Internal | Pilot LoRA experiment. |
| v0.3.0-beta | December 2026 | Internal | Synthetic beta corpus and checkpoint comparison. |
| v0.3.0-rc1 | 21 December 2026 | Internal | RC1 adapter and runtime; held-out predictive evaluation. |
| v0.3.0-rc2 | 22 December 2026 | Internal | Integrated runtime and evaluation work. |
| **v0.3.0-rc3** | **22 December 2026** | **Experimental public pre-release** | **First public release. Verified RC3 adapter, runtime, tool protocol, computational engine and benchmark evidence. 21/21 integrity checks.** |
| v0.4.0 | Ongoing | Internal research | Layer streaming, specialist review, memory-aware evaluation and loopback API. Not released. |

---

## 19. Developer contact information

**OJP Applications Ltd**  
Website: [https://ojpapps.com/](https://ojpapps.com/)  
Source and development (private): [https://github.com/obinnajohnphill/ojp-model](https://github.com/obinnajohnphill/ojp-model)  
Releases and downloads: [https://github.com/obinnajohnphill/ojp-model-releases](https://github.com/obinnajohnphill/ojp-model-releases)

For bugs, documentation corrections and release questions, open an issue in the release repository. For security vulnerabilities, use GitHub's private vulnerability reporting on the release repository:

[https://github.com/obinnajohnphill/ojp-model-releases/security/advisories/new](https://github.com/obinnajohnphill/ojp-model-releases/security/advisories/new)

Please do not include confidential information, credentials or personal data in public issues.
