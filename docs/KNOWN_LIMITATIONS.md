# Known limitations and open risks

## v0.3.1-RC1 cross-platform CLI limitations

- **Limited 30B platform coverage:** Full 30B `IQ2_M` inference was executed only
  locally on Apple Silicon macOS arm64. macOS x86_64, Ubuntu 22.04/24.04 x86_64
  and Windows x86_64 are native-verified for build, tiny-model backend transport
  (Unicode paths + CPU fallback), installer, launchers, `doctor` and clean
  uninstall natively on macOS x86_64, Ubuntu 22.04/24.04 and Windows x86_64
  (plus locally on macOS arm64); they were not benchmarked with the 30B model
  because GitHub-hosted runners lack memory and disk.
- **CPU ISA floor:** Linux and Windows x86_64 runtimes require an x86-64-v3 CPU
  (AVX2/FMA/F16C/BMI2). Older x86_64 CPUs are unsupported by the shipped builds.
- **Acceleration scope:** Metal is enabled in the macOS universal build and works
  on Apple Silicon; Intel macOS uses CPU. CUDA and Vulkan are disabled in shipped
  runtimes. Optional GPU acceleration beyond Metal is untested.
- **Quantisation evidence:** Only `IQ2_M` has full 30B inference evidence. Other
  registry quantisations are pinned for download/verification but untested for
  quality, speed and memory. No requantisation of local weights was performed.
- **No GGUF adapter:** The RC3 MLX-LM adapter is preserved, but no GGUF LoRA
  adapter is published; MLX-to-GGUF LoRA conversion was not verified against MLX.
- **Windows 10 and ARM:** `windows-latest` CI does not separately prove Windows 10
  behaviour, and Windows ARM64/Linux ARM64 are not built or verified.
- **Memory:** `IQ2_M` is ~9.2 GiB on disk; 18 GiB RAM/unified memory is recommended
  and 16 GiB is not verified. Host load and memory pressure materially affect
  latency; numbers in this release are single-host samples, not guarantees.
- **CLI scope:** CLI is a local loopback runner only, no desktop app, no
  production server, no authentication boundary, and heuristic reasoning/tool
  policies remain as in RC3. Outputs can be inaccurate or unsafe.
- **Unicode bridge:** Windows uses ASCII bridging for `llama-server` arguments;
  unusual filesystems without 8.3 names, hardlinks, junctions or writable ASCII
  temp directories may fall back to the original path and fail for non-ASCII model
  paths.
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

- The standalone loopback API is not part of this public release.
- Keep any local server bound to loopback and never expose it publicly.
- No production security audit has been performed.

## Packaging and compatibility

- Full 30B inference is verified only on Apple Silicon MLX and the GGUF `IQ2_M`
  quantisation; other platforms and quantisations are limited as described above.
- No verified Ollama or merged GGUF adapter artefact exists for RC3; conversion
  paths did not pass parity checks.
- Foundation weights, tokenizer files and training data are not bundled.
- v0.4.0 experiments and internal datasets remain unreleased; rights review is open.
