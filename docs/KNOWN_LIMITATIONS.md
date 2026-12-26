# Known limitations and open risks

## v0.3.2-rc1 cross-platform CLI limitations

- **Native platform coverage is hardware-dependent:** Full 30B `IQ2_M`
  inference and benchmark evidence is recorded on Apple Silicon macOS arm64.
  Linux x86_64 CPU variants were built on Ubuntu 22.04 glibc 2.35 and exercised
  in x86-64 Ubuntu containers under Rosetta translation on Apple Silicon; that is
  translated userspace verification, **not** native x86_64 Linux hardware
  verification. Native Linux x86_64 and Windows 10/11 30B hardware verification
  remains pending suitable machines; the exact reproducible commands are in
  `docs/EVALUATION.md`.
- **Windows runtime variants:** The inherited Windows x86-64 runtime is
  x86-64-v3 (AVX2/FMA/F16C/BMI2) only. Baseline/v2 Windows variants and native
  Windows 30B verification were not completed; Windows 10 and Windows 11 were
  not separately tested on this cycle.
- **CPU variants:** Linux packages include baseline (SSE2), x86-64-v2
  (SSSE3/SSE4.1/SSE4.2/POPCNT) and x86-64-v3 (AVX2/FMA/F16C/BMI2) variants with
  automatic feature detection and clear incompatibility refusal. AVX-only and
  AVX-512 binaries are supported by the build script but are not published as
  verified without hardware execution evidence. ARM64 (Windows/Linux) is not
  built and x86 emulation is not presented as native ARM64 support.
- **GPU acceleration:** Metal is verified on Apple Silicon. CUDA/Vulkan/ROCm/SYCL
  build flags and detection hooks exist, but no GPU runtime is advertised as
  verified because no compatible GPU hardware/driver was available for actual
  30B inference testing. CPU-only distributions remain functional without
  GPU-specific dependencies; automatic fallback is implemented when a GPU
  backend is absent or fails.
- **Quantisation evidence:** `IQ2_M` has full validated 30B OJP-template
  inference evidence. `IQ1_M` was downloaded, SHA-256 verified, loaded and
  generated tokens on Apple Silicon macOS and translated x86-64 Linux, but its
  degraded output failed the OJP structured-response parser in tested prompts;
  it is not recommended as a validated OJP Model quantisation. The other pinned
  registry entries (`IQ2_XS`, `IQ2_S`, `IQ3_M`, `Q3_K_M`, `Q4_K_M`, `Q5_K_M`,
  `Q6_K`) are size/SHA-256 download-verifiable only. `Q8_0` is not published in
  the pinned upstream repository. No re-quantisation or up-quantisation was
  performed.
- **Memory:** `IQ2_M` is ~9.2 GiB on disk; 18 GiB unified memory is verified on
  Apple Silicon and 16 GiB is **not** empirically verified. Use low-memory
  profiles where appropriate and validate on actual hardware; do not assume the
  30B model supports 8 GiB or 16 GiB systems.
- **Profiles:** Profiles are runtime defaults (context, batch/ubatch, KV cache
  type, mmap/mlock/flash-attention); they do not change model weights. Peak RSS
  measurement uses OS process RSS sampling and may not fully represent unified
  GPU allocations on every backend.
- **No GGUF adapter:** The RC3 MLX-LM adapter is preserved, but no GGUF LoRA
  adapter is published; MLX-to-GGUF LoRA conversion was not verified against MLX.
- **Unicode bridge:** Python/config paths are Unicode-native; Windows uses
  ASCII bridging for the pinned narrow-C-argv `llama-server`, preferring 8.3
  short paths/hardlinks/junctions and avoiding large model copies. Unusual
  filesystems without those facilities may fall back or fail with a diagnostic.
- **CLI scope/security:** CLI is a local loopback runner only, no desktop app,
  no production server, no authentication boundary, and heuristic reasoning/tool
  policies and prompt-injection risks remain as in RC3. The internal security
  assessment is not an independent production audit.
- **v0.4.0 and datasets:** Internal v0.4.0 research and datasets remain
  untouched, unreleased and excluded.

OJP Model v0.3.0-RC3 is an experimental pre-release. The following limitations apply
to the release, documentation and evidence.

## Evaluation scope

- Small internal suites only: integrated recovery 20 prompts, adaptive reasoning 7
  prompts and native smoke 4 hand-written prompts.
- No independent comprehensive evaluation, adversarial testing or release-scale
  benchmark has been completed.
- Native smoke prompts explicitly name the intended tool, which makes selection
  easier than realistic requests.
- Earlier Ollama smoke runs used an older baseline and are not RC3 evidence.
- Deterministic suites cover the compute engine, registry and parser, not general
  language-model accuracy.

## Runtime and latency

- Native tool inference is slow (tens of seconds per turn in the smoke evidence).
- The quantised base is roughly 9.23 GiB on disk and resident during ordinary
  inference; an 18 GiB host can experience memory pressure when other applications
  are active.
- System swap is machine-wide and memory guards cannot prevent all transient spikes.
- Low-memory paged streaming is experimental and can take minutes per question; it
  is not an interactive path.
- No merged or requantised adapter has passed parity testing on the verified host.

## Model behaviour

- Reasoning selection and tool availability policy are heuristic.
- Ordinary natural-language prompt injection remains possible.
- The model has no comprehensive bias, safety or domain evaluation.
- British English and tool use are demonstrated on small targeted examples.
- Outputs can be inaccurate or unsafe; validate independently.

## API and security

- The standalone loopback API has mock safety tests and one live smoke only.
- Keep the API bound to loopback and never expose it publicly.
- No production security audit has been performed.

## Packaging and compatibility

- Only Apple Silicon MLX is verified.
- No verified Ollama or GGUF artefact exists for RC3; conversion paths did not pass
  parity checks.
- Foundation weights, tokenizer files and training data are not bundled.
- v0.4.0 experiments and internal datasets remain unreleased; rights review is open.


## Update 26 December 2026

- Native Linux x86_64 CPU-only 30B IQ2_M inference is now verified (Ubuntu runner, 16 GiB RAM, 207.9 s, max RSS 9.89M KiB, 0 swaps). This does **not** verify GPU acceleration, Windows, Intel macOS, 16 GiB performance, or RC3 adapter conversion.
- RC3 LoRA adapter remains an MLX-LM adapter on the preserved RC3 macOS Apple Silicon baseline; no verified GGUF/llama.cpp merge or conversion exists. Full 16-bit merge of the 27.85B-parameter foundation needs ~52 GiB plus overhead, exceeding this 18 GiB host.
- OJP Vision 0.1.0, OJP Reranker 0.1.0 and experimental OJP Mobile 0.6B/1.7B artefacts are published separately in release `v0.4.0-capabilities`; see the signed registry `2026.12.26.2`. Mobile app native on-device runtime integration and physical-device verification remain outstanding.
