# Changelog

All notable changes to OJP Model releases are recorded here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Versions follow a pre-release numbering scheme; v0.3.0-RC3 is an experimental public pre-release.

## [0.3.1-rc1] — 2026-12-24 — Cross-platform CLI pre-release

**Release title:** OJP Model v0.3.1-RC1 — Cross-Platform CLI Pre-Release  
**Classification:** Experimental public pre-release  
**Tag:** `v0.3.1-rc1`

Experimental cross-platform GGUF/llama.cpp command-line pre-release. The RC3 MLX adapter, runtime, fine-tuning and quantisation configurations, benchmarks, research documentation and licences are preserved unchanged; v0.4.0 remains unreleased.

### Added

- Standard-library Python CLI `ojp-model` with `ask`, `chat`, `models`, `download`, `verify`, `doctor`, `smoke`, `benchmark` and `config` commands.
- Pinned llama.cpp `v1.2.0` (build `13368`, commit `7b923e60a`) runtime build pipeline with SHA-256-verified source tarball and native builds for macOS universal, Linux x86_64 and Windows x86_64.
- Native runtime archives `ojp-runtime-macos-universal.zip`, `ojp-runtime-linux-x86_64.zip` and `ojp-runtime-windows-x86_64.zip`, each containing `llama-server`, `LICENSE`, `runtime.json` and `SHA256SUMS`.
- Installer with install/upgrade/status/uninstall/purge, runtime validation, preserved user data and POSIX/CMD/PowerShell launchers.
- GGUF model registry with pinned sizes and SHA-256s, verified downloads, GGUF metadata/architecture checks, persistent configuration, `OJP_*` environment variables, CPU fallback (`--gpu-layers 0`), Metal on Apple Silicon and a Windows Unicode-path ASCII bridge.
- Free GitHub Actions cross-platform CI on Ubuntu 22.04/24.04, macOS x86_64 (`macos-15-intel`) and Windows x86_64 (`windows-latest`) with native runtime builds, real tiny-model backend smoke (Unicode paths + CPU fallback), install/launcher/uninstall verification and deterministic release packaging. Apple Silicon arm64 was verified locally on an Apple M3 Pro.
- Cross-platform CLI documentation and compatibility matrix.

### Verified evidence

- Local Apple M3 Pro (arm64, Metal) 30B `IQ2_M` inference with the CI-built universal runtime: `ready` answer, 18 completion tokens, 614 prompt tokens, 27.513 s wall time, 71.15 prompt tokens/s and 9.29 generation tokens/s (benchmark sample, 24 tokens in 11.174 s); full 30B evidence is limited to `IQ2_M` on macOS arm64, and latency varies with host load.
- Native runtime smoke, install and clean uninstall/purge verified on macOS x86_64 (`macos-15-intel`), Ubuntu 22.04/24.04 x86_64 and Windows x86_64 (`windows-latest`); native `doctor` and launcher checks verified on macOS x86_64, Ubuntu 22.04/24.04 x86_64, Windows x86_64 (`windows-latest`, CMD/PowerShell launchers) and locally on macOS arm64.
- Cross-platform unit/integration tests and deterministic CLI smoke run natively on all four CI host labels (Ubuntu 22.04, Ubuntu 24.04, macOS x86_64 and Windows x86_64); macOS arm64 was verified locally.
- Binary architectures verified: Mach-O universal `[x86_64, arm64]`, ELF x86_64 and PE x86_64.
- All release assets are below GitHub's 2 GiB per-asset limit and avoid duplicating foundation weights.

### Limitations

- Only `IQ2_M` has full 30B inference evidence; other pinned quantisations are not inference-tested.
- Full 30B inference was not run on Linux/Windows CI hosts; those platforms use the pinned tiny-model backend smoke.
- Linux/Windows x86_64 runtimes require an x86-64-v3 CPU.
- CUDA/Vulkan are disabled; Windows ARM64 and Linux ARM64 are not built or verified.
- No GGUF LoRA adapter or MLX-to-GGUF adapter conversion is published or verified.
- Windows 10 itself and hosts below 18 GiB RAM/unified memory for 30B inference are not separately verified.

## [0.3.0-rc3] — 2026-12-22 — Initial public release

**Release title:** OJP Model v0.3.0-RC3 — Initial Public Release  
**Classification:** Experimental public pre-release  
**Tag:** `v0.3.0-rc3`

### Added

- First public release of the OJP Model rank-4 LoRA adapter and RC3 runtime.
- Verified MLX inference runtime (`scripts/ojp_runtime_rc3_optimised.py`).
- Adaptive reasoning policy with `auto`, `low`, `medium`, `high` and `xhigh` levels and escalation on incomplete generations.
- Native ATEM tool-calling protocol with six registered tools and sequential tool execution.
- Deterministic computational engine with bounded AST arithmetic and string operations.
- Adapter configuration and 503,808-parameter adapter weights.
- British English chat template and system prompt.
- Reproducible installation, foundation download and verification scripts.
- Pinned direct dependency manifest and full verified environment record.
- Public model card, compatibility matrix, security policy, contribution guidelines and upstream notices.
- SHA-256 checksum manifest for the release files and foundation checkpoint.
- Release manifest and automated local/CI release packaging script.
- OJP Model branding assets (banner and icon) derived from the OJP Applications Ltd mark.
- Re-verified native tool smoke suite: 4/4 prompts and 5/5 tool invocations, recorded in `benchmarks/v0.3.0-rc3-native-smoke.json`.
- v0.4.0 research summary (not released) in `docs/RESEARCH_v0.4.0.md`.

### Verified evidence

- Integrated capability evaluation: 20/20, average 15.02 seconds.
- Deterministic computational engine: 217/217.
- Tool registry validation: 24/24.
- ATEM parser validation: 14/14.
- Adaptive reasoning evaluation: 7/7; 35.59% latency reduction against fixed high reasoning.
- Native tool smoke tests: 4/4; 5/5 successful tool invocations; average 56.95 seconds per prompt.
- Release integrity: 21/21 baseline SHA-256 entries verified.
- Clean environment installation and deterministic tests verified.

### Changed

- Published the previously local-only adapter kit after verifying upstream Apache 2.0 redistribution terms and preserving upstream attribution.
- Updated the native tool evidence to a machine-readable JSON record; the earlier 4/4 Ollama smoke result was from `ojp-model:0.2.0` and is not used as RC3 evidence.
- Clarified that the earlier Ollama builds contain the customised quantised foundation, not the RC3 LoRA adapter.
- Clarified that foundation weights are not bundled and are downloaded from the authorised upstream source.
- Clarified that the RC3 release has no production API; the experimental loopback API is v0.4.0 research.
- Clarified that v0.4.0 is internal research and is not released.

### Security

- Added a security policy and private vulnerability reporting process.
- Documented prompt injection, tool execution, memory pressure and supply-chain risks.
- Preserved the bounded computational engine and argument validation.
- No production security audit has been performed.

### Known issues and limitations

- Internal, small-sample evaluation only; no independent comprehensive evaluation.
- Not production-ready.
- Native tool calling is slow and evaluated on four hand-written prompts.
- Rank-4, single-layer adapter with limited capacity.
- Synthetic training data not distributed; redistribution review remains open.
- No model merging, GGUF conversion or verified Ollama RC3 artefact.
- MLX-only; Apple Silicon only; memory pressure risk on 16 GiB machines.
- Prompt injection remains possible.
- v0.4.0 research is incomplete and not released.

### Not included

- Foundation weights.
- v0.4.0 datasets, checkpoints and evaluation traces.
- Training datasets and legacy specialist drafts.
- A production API server.
- Earlier Ollama builds as RC3.
- GGUF or merged model weights.

## [0.3.0-rc2] — 2026-12-22 — Internal

### Added

- Integrated runtime and evaluation work.
- Additional RC2 capability and reasoning evaluation.

### Changed

- Refined runtime and tool policies.

### Notes

- Internal release candidate. Not publicly distributed.
- Superseded by v0.3.0-RC3 for public release.

## [0.3.0-rc1] — 2026-12-21 — Internal

### Added

- Rank-4 LoRA adapter (503,808 parameters) trained with Apple MLX.
- Held-out predictive evaluation against the foundation and earlier checkpoints.
- RC1 runtime and initial deterministic computational engine.
- Native tool protocol and registry foundations.

### Notes

- Held-out test loss 2.0064499378 and perplexity 7.4368690809 on the synthetic corpus.
- Functional capability evaluation was pending at this stage.
- Internal release candidate. Not publicly distributed.

## [0.3.0-beta] — 2026-12-21 — Internal

### Added

- Synthetic beta corpus: 500 training, 100 validation and 100 held-out test examples.
- Beta LoRA training and checkpoint comparison (50, 100, 150 and 500 iterations).
- Checkpoint 100 selected following comparative evaluation.
- Initial reasoning and context evaluations.

### Notes

- Synthetic, template-based data; not independently validated.
- Internal experiment. Not publicly distributed.

## [0.3.0-alpha] — 2026-12-21 — Internal

### Added

- Pilot LoRA fine-tuning experiment.
- Initial comparison of pilot and beta checkpoints.
- Early context and reasoning evaluations.

### Notes

- Internal pilot. Not publicly distributed.

## [0.2.0] — 2026-12-20 — Earlier local build

### Added

- Earlier customised quantised foundation with an OJP system prompt.
- Local Ollama packaging (`ojp-model:0.2.0` and related tags).
- Early tool-selection smoke tests using the Ollama API.

### Notes

- This build does **not** contain the RC3 LoRA adapter.
- It must not be presented as RC3 or as containing the RC3 fine-tuning improvements.
- Not published as part of the v0.3.0-RC3 release.

## [0.4.0] — Ongoing — Internal research (unreleased)

### In progress

- Layer-by-layer weight streaming for low-memory training and evaluation.
- Memory-aware evaluation infrastructure and pressure guards.
- Standalone loopback API.
- Specialist data review and small specialist training experiments.
- Native tool reliability and feasibility trials.
- Fresh regression and independent evaluation planning.

### Status

- Not released. Functional evaluation, redistribution review and release requirements remain incomplete.
- Some experiments show no incremental gain or strict-success rates below project thresholds.
- Datasets and checkpoints remain private pending redistribution review.
- No v0.4.0 artefact is published.

See [`docs/RESEARCH_v0.4.0.md`](docs/RESEARCH_v0.4.0.md) for a summary.
