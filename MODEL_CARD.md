# OJP Model v0.3.1 — model card

## Cross-platform CLI pre-release note

**Release:** OJP Model v0.3.1 — Cross-platform GGUF CLI release  
**Tag:** `v0.3.1`  
**Status:** Experimental public release. Not production-approved.  
**Source:** <https://github.com/obinnajohnphill/ojp-model>  
**Releases:** <https://github.com/obinnajohnphill/ojp-model-releases>  
**Company:** <https://ojpapps.com/>

v0.3.1 does not retrain, merge, requantise or replace any OJP weights. It adds
a cross-platform command-line runner (macOS universal, Linux x86_64 and Windows
x86_64) that runs standard GGUF conversions of the Muse Glimmer 1.5 30B foundation
through a pinned llama.cpp `v1.2.0` (build `13368`, commit `7b923e60a`) runtime,
reusing the RC3 deterministic compute engine, ATEM tool protocol, adaptive
reasoning and tool policy. Foundation GGUF weights are **not bundled**; the CLI
downloads the pinned upstream quantisation on demand and verifies its SHA-256.
Only `IQ2_M` has full 30B inference evidence in this release, recorded on Apple
Silicon macOS arm64 with Metal; the other pinned quantisations are untested for
quality and performance. macOS x86_64, Linux x86_64 and Windows x86_64 are
native-verified for build, tiny-model backend smoke, Unicode paths, CPU fallback,
installation, launchers, `doctor` and clean uninstall, but full 30B inference was
not run on hosted CI runners. Windows ARM64,
Linux ARM64, CUDA and Vulkan are not built or verified. The MLX adapter remains the
RC3 baseline; no GGUF LoRA adapter or MLX-to-GGUF adapter conversion is published
or verified. Experimental public release only; not production-approved.

The RC3 model card follows for the preserved baseline MLX adapter and runtime; no RC3 weights, configs, benchmarks or licences were changed.

---

# OJP Model v0.3.0-RC3 — model card

**Release:** OJP Model v0.3.0-RC3 — Initial Public Release  
**Tag:** `v0.3.0-rc3`  
**Status:** Experimental public release. Not production-approved.  
**Developer:** OJP Applications Ltd  
**Source:** <https://github.com/obinnajohnphill/ojp-model>  
**Releases:** <https://github.com/obinnajohnphill/ojp-model-releases>  
**Company:** <https://ojpapps.com/>

## Summary

OJP Model is an experimental local English text assistant customised by OJP
Applications Ltd. RC3 pairs the OJP Model v0.3.0-rc1 rank-4 LoRA adapter, applied
at runtime strength `0.25`, with an optimised MLX runtime, adaptive reasoning
selection and deterministic computational tools.

The foundation model is a community `oQe` mixed-precision MLX text checkpoint of
Meta Muse Glimmer 1.5 30B (about 27.85 billion text parameters). OJP did not create
that quantisation. **No foundation weights, tokenizer files or training data are
bundled in this release.** Users must obtain the foundation separately and comply
with its upstream licence and usage policy.

## Model details

| Field | Value |
|---|---|
| Release name | OJP Model v0.3.0-RC3 — Initial Public Release |
| Version / tag | `0.3.0-rc3` / `v0.3.0-rc3` |
| Status | Experimental release candidate / pre-release |
| Production approved | No |
| Developer | OJP Applications Ltd |
| Foundation | Meta Muse Glimmer 1.5 30B, community `oQe` mixed-precision MLX text quantisation |
| Foundation parameters | 27,854,781,000 (text backbone) |
| Base redistribution | Not bundled; obtain separately from the upstream publisher |
| Adapter | OJP Model v0.3.0-rc1 LoRA |
| Adapter parameters | 503,808 trainable parameters |
| Adapter geometry | Rank 4, one adapted layer |
| Adapter checkpoint | Iteration 100 |
| RC3 adapter strength | `0.25` (effective LoRA scale `2.0`) |
| Training method | Quantised LoRA using MLX / MLX-LM |
| Language | English (British English defaults) |
| Inference framework | Apple MLX |
| Runtime | `scripts/ojp_runtime_rc3_optimised.py` |
| Tool protocol | ATEM, six registered deterministic tools |
| Native tool calling | Experimental; four smoke tests only |
| Licensing | Apache 2.0 for OJP work; upstream Apache 2.0 plus Muse Glimmer Usage Policy |

## Intended use

- Local research and experimentation on Apple Silicon with MLX.
- Testing an experimental British English assistant with deterministic tools for
  arithmetic, string reversal, character and word counting, case conversion and
  text-splitting tasks.
- Reproducing the verified deterministic suites and the small RC3 evaluation
  evidence.

## Out-of-scope use

Do not use RC3 for production systems, safety-critical applications, medical,
legal, financial or employment decisions, autonomous high-impact actions, or any
use prohibited by the Muse Glimmer Usage Policy. The model has not received an
independent comprehensive evaluation, adversarial red-teaming or a production
security audit. Outputs can be inaccurate, incomplete or unsafe and must be
validated independently.

## Training and data

The RC3 adapter is the retained v0.3.0-rc1 adapter trained with quantised LoRA on
OJP-generated synthetic instruction examples. The adapter manifest records 100
validation examples, validation loss `2.161764144897461` and validation perplexity
`8.686448302845571` at the selected iteration. Training data is not distributed in
this release. The internal v0.4.0 research datasets have unresolved provenance and
rights review and are not part of this release; v0.4.0 is not released.

## Evaluation evidence

| Suite | Result | Recorded metric |
|---|---:|---|
| Integrated recovery | 20/20 | Average 15.02 s |
| Adaptive reasoning | 7/7 | Fixed high 18.88 s → adaptive 12.16 s (35.59% reduction) |
| Computational engine | 217/217 | Deterministic local suite |
| Tool registry | 24/24 | Deterministic local suite |
| ATEM parser | 14/14 | Deterministic local suite |
| Native tool smoke | 4/4 | Five tool invocations including one sequential pair |

The native smoke manifest records four hand-written prompts that name the intended
tool, a 4/4 pass and five successful tool invocations. The checked-in archived run
in `benchmarks/v0.3.0-rc3-native-smoke.json` records an average of 56.95 s; the
release manifest records 62.25 s from the manually observed terminal run. Both are
slow and neither is an independent evaluation.

All results are small internal checks on an Apple M3 Pro with 18 GiB unified
memory. The integrated suite has 20 prompts and the native smoke has four. They do
not establish general accuracy, semantic robustness, prompt-injection resistance or
independence. See `docs/EVALUATION.md` and `docs/KNOWN_LIMITATIONS.md` in the source
repository.

## Limitations and risks

- Independent comprehensive evaluation is pending.
- Native tool calling is demonstrated on four smoke tests only and remains slow.
- Reasoning and tool-availability selection are heuristic.
- No production security audit has been performed. The loopback API has mock tests
  and one live smoke, not broad live qualification.
- The loopback API must remain bound to loopback and must not be exposed publicly.
- Model merging, GGUF/Ollama conversion and deployment packaging are unverified.
  No RC3 Ollama or GGUF build is published, and earlier Ollama smoke results do not
  represent RC3.
- The ~9.23 GiB quantised base plus inference buffers can trigger memory pressure
  on an 18 GiB host when other applications are active.
- Outputs are English-focused and may contain errors or unsafe content.
- v0.4.0 experiments are incomplete and are not released.

## Upstream terms and attribution

- Base model: [meta-models/Muse-Glimmer-1.5-30B](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B),
  Apache License 2.0 and Muse Glimmer Usage Policy.
- Community MLX quantisation:
  [PokeBench/Muse-Glimmer-1.5-30B-oQe-9.2G-MLX](https://huggingface.co/PokeBench/Muse-Glimmer-1.5-30B-oQe-9.2G-MLX).
- OJP Model source, documentation, branding and OJP-authored adapter weights:
  Apache License 2.0, Copyright 2026 OJP Applications Ltd.

No foundation weights are redistributed. Copies of the recorded upstream licence
and usage policy are supplied in `third_party/Muse-Glimmer-1.5-30B/` in this source
repository and in `licenses/` in the release package.

## Verification

The RC3 baseline contains 21 SHA-256 entries in
`releases/v0.3.0-rc3/SHA256SUMS` in this repository. The release page publishes a
`SHA256SUMS` asset covering the nine download assets, and the public package
(`ojp-model-v0.3.0-rc3-public.zip`) includes the payload files, documentation,
licences, install and verify scripts plus an internal `SHA256SUMS` manifest
covering every packaged file. Verify downloads against the trusted checksum
manifest from the release page before extracting or loading anything.
