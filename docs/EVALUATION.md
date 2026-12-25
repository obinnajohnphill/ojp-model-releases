## v0.3.2-rc1 cross-platform CLI evidence

All 30B results below are internal engineering observations, not independent
benchmarks or performance guarantees. Verification levels are labelled
explicitly: **native hardware**, **container/emulated userspace**,
**build-verified only** or **download-verified only**. A tiny-model smoke test is
never presented as 30B inference evidence.

### Apple Silicon macOS arm64 (native hardware) — IQ2_M

Host: Apple M3 Pro, arm64, 18 GiB unified memory, macOS 27.2.1, Metal.
Model: `Muse-Glimmer-1.5-30B.i1-IQ2_M.gguf`, 9,845,178,944 bytes, SHA-256
`3fe4635089eecfee05275f76d68f40507c670dfbc8fe1979a29c257e18b505bc` (full SHA-256
verified). Runtime: pinned llama.cpp `1.2.0` build `13368` commit `7b923e60a`,
macOS universal binary `fb8fc482…`. Evidence file:
`benchmarks/platform-benchmark-macos-arm64-iq2m.json`.

Commands (`scripts/benchmark_matrix.py --model iq2_m --profiles balanced
low-memory --max-tokens 160 --runs 1 --output …` plus CLI `ask --stream` and
`chat` checks):

| Profile | Load s | Unload s | Peak RSS MiB* | Results (prompt tokens / completion tokens, prompt tok/s, gen tok/s, elapsed s) |
|---|---:|---:|---:|---|
| `balanced` (ctx 8192, batch default, f16 KV) | 20.685 | 0.147 | 382.4 | coding: 628/40, 38.92, 9.47, 4.904, check pass (`def add(a, b): return a + b`); instruction following: 618/20, 32.95, 9.41, 2.626, pass (`READY`); summarisation: 624/99, 34.66, 9.41, 11.150, pass; reasoning: 643/112, 71.58, 9.36, 20.909, **check false** (answered `£0.10` instead of `£0.05`) |
| `low-memory` (ctx 2048, batch 256/µbatch 128, q4_0 KV) | 2.642 | 0.262 | 8977.5 | coding: 628/39, 39.13, 9.36, 4.835, pass; instruction: 618/20, 34.97, 9.26, 2.633, pass; summarisation: 624/100, 34.37, 9.31, 11.388, pass; reasoning: 643/106, 72.77, 9.32, 20.130, **check false** (`10p`) |

Additional native macOS checks (both profiles):

- **Multi-turn conversation:** turn 1 `OK`, turn 2 codeword `HORIZON`, check pass;
  642 prompt tokens; turn-2 elapsed 3.296 s (`balanced`) / 3.340 s (`low-memory`).
- **Streaming SSE:** 26 content chunks; time-to-first-token 2.440 s
  (`balanced`) / 2.525 s (`low-memory`); elapsed 5.227 s / 5.341 s; finish
  `stop`; coherent three-sentence response; pass.
- **Invalid-input recovery:** malformed request rejected with HTTP 400
  (`Expected 'messages' to be an array`); server remained healthy and answered
  `READY` on the following request; pass.
- **Model unload/termination:** server stopped cleanly with no lingering
  process; pass.
- **CPU fallback (earlier verified runtime):** full 30B `IQ2_M` with
  `--gpu-layers 0` answered `ready`; 18 completion tokens, 614 prompt tokens,
  98.943 s wall, load 14.403 s, llama-server 10.25 prompt tok/s and 0.70
  generation tok/s (an earlier heavier-load run took 320.422 s). Metal is much
  faster than CPU fallback on this host.
- **CLI `ask --stream` smoke:** `Reply with the single word: ready.` produced
  `ready` with the low-memory profile on the verified universal binary (streamed
  output; `n_ctx_slot=2048`; 18 completion tokens).
- **Deterministic CLI smoke:** 8/8 checks passed.

\* Peak RSS sampled from the `llama-server` process via `ps`; Metal/unified
memory accounting is not fully consistent between profiles/backends (balanced
reported much lower process RSS than low-memory while generation speed was
similar). Treat RSS as a lower-bound process observation, not total system or
VRAM consumption.

### IQ1_M (30B, smaller quantisation) — tested but degraded

- **macOS arm64 native:** `IQ1_M` (7,062,222,144 bytes, SHA-256
  `ac66b502…`, full SHA-256 verified, `muse-glimmer`) loaded and generated tokens
  with the OJP template: 614 prompt tokens, 17 completion tokens, prompt 67.65
  tok/s, generation 8.76 tok/s, total 10.903 s, load 5.182 s. The produced
  structured output **failed the OJP/Harmony peg-native parser** (`unparsed
  peg-native output: to=self … to user:ready`) and returned HTTP 500. A
  simple-template diagnostic (449 prompt tokens, 48 completion tokens, 13.252 s)
  generated identity text truncated at the token limit. Evidence:
  `benchmarks/platform-benchmark-macos-arm64-iq1m.json`.
- **Linux x86_64 translated userspace:** see below; same structured-output parse
  failure occurred, with model loading/token generation confirmed.
- **Classification:** model load/SHA-256/token generation verified; **not a
  validated OJP CLI quantisation** (degraded quality); IQ2_M remains the
  recommended verified configuration.

### Linux x86_64 — Ubuntu 22.04 build + container/translated evidence

Runtime binaries: `baseline` SHA-256 `916f2fca0c566894d1ea022eb89e614914e0ac532697ab4d639527034b31e0b4`
(SSE2), `x86-64-v2` `1261950d2f135a31f8cd306ae0ef06cbde70566a987d37ee04b09315465891a0`
(SSSE3/SSE4.1/SSE4.2/POPCNT), `x86-64-v3` `6b4037f5f1afcaa2d2bc84d6991393f2495dbd3438f29f44ce5837070e9a1c38`
(AVX2/FMA/F16C/BMI2). Baseline and v2 built in Ubuntu 22.04 (GCC 11.4, glibc
2.35); all three execute `--version` on Ubuntu 22.04 and Ubuntu 24.04 x86_64
containers. `doctor` auto-selected `x86-64-v2` on an x86_64 guest whose reported
flags lacked AVX2, probed Unicode filesystem paths successfully, and passed the
tiny-model smoke (binary-architecture, version, pinned-version, tiny-model,
unicode-paths-prepared, chat-completion, cpu-fallback). Evidence file:
`benchmarks/platform-benchmark-linux-x86_64-iq1m-translated.json`.

**18 GiB / 16 GiB note:** the translated x86_64 guest had 8.8 GiB RAM and ran
the 7.06 GiB `IQ1_M` model with the `low-memory` profile and 4 threads; this is
not a native 16 GiB test and does not validate 16 GiB 30B `IQ2_M`.

**Full 30B model test in translated x86_64 Linux (NOT native x86_64 hardware):**

- Guest: OrbStack Ubuntu 22.04 x86_64 VM (glibc 2.35, Python 3.10.12, 8.8 GiB
  RAM) running under Rosetta translation on Apple Silicon; CPU vendor
  `VirtualApple`; 4 threads (more threads caused severe emulation contention).
- `IQ1_M` with OJP template, low-memory profile: 191 prompt tokens, 32
  completion tokens; prompt 460.344 s (0.41 tok/s), generation 92.359 s
  (0.34 tok/s), total 552.703 s, load 14.459 s. Model load/token generation
  completed; output failed OJP peg-native parsing (`to=self ...`) and no valid
  answer was returned.
- `IQ1_M` streaming smoke with simple chat template, low-memory profile: 26
  prompt tokens, 24 completion tokens; prompt 63.623 s (0.41 tok/s), generation
  59.682 s (0.39 tok/s), total 123.305 s, wall 139 s, load 14.119 s; streamed
  coherent partial text (`1. Hmm, let's see: the user wants a "ready" text...`),
  finish `length`, clean shutdown. Exact instruction following was not achieved.
- Because Rosetta translates at ~0.4 prompt/gen tok/s for this 30B model,
  representative multi-turn/coding/summarisation suite and native 30B `IQ2_M`
  were not completed on Linux; native x86_64 hardware is required.

Reproducible native commands once suitable hardware is available:

```sh
python scripts/ojp_install.py install \
  --runtime-archive /path/to/ojp-runtime-linux-x86_64.zip \
  --home "$HOME/.ojp-model"
ojp-model doctor --json
ojp-model download iq2_m
python scripts/benchmark_matrix.py \
  --model-path "$HOME/.ojp-model/models/Muse-Glimmer-1.5-30B.i1-IQ2_M.gguf" \
  --model iq2_m --server-binary "$HOME/.ojp-model/app/runtime/linux-x86_64/llama-server" \
  --profiles low-memory balanced --max-tokens 160 --runs 1 \
  --output benchmarks/native-linux-x86_64-iq2m.json
```

### Windows x86_64 — build-verified only / 30B native verification pending

The v0.3.2-rc1 Windows runtime asset wraps the same x86-64-v3 PE binary verified
in v0.3.1 (static MSVC runtime, SHA-256 `3ad708c5…`); Windows build/tiny-smoke,
install/doctor/launcher checks from v0.3.1 remain applicable. No native Windows
10/11 machine or VM was available in this cycle for full 30B inference; this
remains an explicit hardware dependency. Native Windows 10 and 11 must be tested
separately with:

```powershell
python scripts\ojp_install.py install --runtime-archive C:\path\to\ojp-runtime-windows-x86_64.zip --home "$env:LOCALAPPDATA\ojp-model"
& "$env:LOCALAPPDATA\ojp-model\bin\ojp-model.ps1" doctor --json
& "$env:LOCALAPPDATA\ojp-model\bin\ojp-model.ps1" ask --max-tokens 64 "Reply with the single word: READY."
```

### Quantisation registry and integrity

The pinned upstream API metadata and LFS SHA-256 values were audited on
25 December 2026; all nine registry entries match the upstream repository
`mradermacher/Muse-Glimmer-1.5-30B-i1-GGUF` (revision
`183ae6038c4156354ce5997ebfc64a900822c71b`). Evidence:
`benchmarks/quantisation_registry_audit.json`. `Q8_0` is not present upstream.

| Key | File size (bytes) | Pinned SHA-256 short | Local full hash | Inference status |
|---|---:|---|---|---|
| `iq1_m` | 7,062,222,144 | `ac66b502…` | verified | Load/token generation tested; OJP structured response failed parsing (degraded quality) |
| `iq2_xs` | 8,713,868,608 | `ca2fb226…` | not downloaded | Download-verified registry/provenance only |
| `iq2_s` | 9,130,803,776 | `53e5327e…` | not downloaded | Download-verified registry/provenance only |
| `iq2_m` | 9,845,178,944 | `3fe46350…` | verified | **Full validated 30B inference evidence** (Apple Silicon macOS) |
| `iq3_m` | 12,818,297,664 | `7ae0a55a…` | not downloaded | Download-verified registry/provenance only |
| `q3_k_m` | 13,680,542,528 | `81b431e9…` | not downloaded | Download-verified registry/provenance only |
| `q4_k_m` | 16,935,316,544 | `649c142e…` | not downloaded | Download-verified registry/provenance only |
| `q5_k_m` | 19,811,400,768 | `b17a3df9…` | not downloaded | Download-verified registry/provenance only |
| `q6_k` | 22,867,240,256 | `ba6bdca0…` | not downloaded | Download-verified registry/provenance only |

Disk capacity and RAM in this environment were insufficient to download/infer
the larger quantisations; no requantisation or up-quantisation was performed.

### CPU and GPU compatibility matrices

| CPU/backend | Available runtime | Verification | Notes |
|---|---|---|---|
| Apple Silicon arm64 | macOS universal Metal+CPU | Native verified | Metal + CPU fallback; full 30B IQ2_M evidence |
| x86-64 baseline (SSE2) | Linux `baseline` | Container/emulated build+version/smoke | No native old-CPU hardware test |
| x86-64-v2 (SSE4.2) | Linux `x86-64-v2` | Container/emulated selection+version/smoke+30B IQ1_M load/generation | Selected automatically on guest without AVX2 |
| x86-64-v3/AVX2 | Linux `x86-64-v3`; Windows `x86-64-v3` | Linux container/emulated version; Windows inherited build verification | Full native 30B verification pending hardware |
| AVX-only / AVX-512 | Build profiles in `build_runtime.py` | Not published/verified | Requires hardware execution evidence |
| Metal | macOS universal | Native verified on M3 Pro | `--list-devices` reports Apple M3 Pro 13,639 MiB |
| CUDA / Vulkan / ROCm / SYCL | Build flags + detection hooks | Not verified/published | No compatible GPU hardware/driver available; CPU fallback implemented |

### Security and reliability

Internal engineering assessment documented in
[docs/SECURITY_ASSESSMENT.md](SECURITY_ASSESSMENT.md): no shell/filesystem/network
tool exists in the deterministic registry; malformed GGUF headers and archive
path traversal are rejected; local loopback binding; secret/private-path scan
passes; prompt injection remains possible and no independent production audit or
immunity claim is made. Cross-platform unit/integration suite (78 tests in the
private tree) passed locally including streaming, CPU/GPU selection, profiles,
malformed inputs and tool-policy regressions.

### Remaining hardware dependencies

- Native x86_64 Linux machine (Ubuntu 22.04/24.04 or compatible) with ≥18 GiB
  RAM (16 GiB IQ2_M unverified) for native 30B `IQ2_M` benchmark/reliability
  suite.
- Native Windows 10 and Windows 11 x86_64 machines for separate installation,
  doctor, launcher, Unicode and full 30B inference verification.
- NVIDIA CUDA, AMD Vulkan/ROCm and Intel Vulkan hardware/drivers for actual GPU
  inference testing before publishing GPU runtime packages.
- 16 GiB physical host for empirical IQ2_M memory testing; 8 GiB is not
  supported/claimed for 30B IQ2_M.
- Physical ARM64 Windows/Linux hardware for native ARM64 builds (not emulation).

# RC3 baseline evaluation

This document summarises the verified RC3 baseline evidence and how to reproduce
the deterministic checks. All numbers are small internal evaluations on an Apple
M3 Pro with 18 GiB unified memory. They are not independent or adversarial
benchmarks.

## Verified baseline results

The baseline manifest is `releases/v0.3.0-rc3/manifest.json` and its checksum list
is `releases/v0.3.0-rc3/SHA256SUMS` (21 entries).

| Suite | Passed / total | Evidence file | Notes |
|---|---:|---|---|
| Integrated recovery | 20/20 | `benchmarks/v0.3.0-rc3-optimised.json` | Average 15.02 s; British English 5/5 |
| Adaptive reasoning | 7/7 | `benchmarks/rc3-adaptive-reasoning.json` | Fixed high 18.88 s vs adaptive 12.16 s (35.59% reduction) |
| Computational engine | 217/217 | `benchmarks/ojp-compute-test.json` | Deterministic local suite |
| Tool registry | 24/24 | `benchmarks/ojp-tool-registry.json` | Deterministic local suite |
| ATEM parser | 14/14 | `benchmarks/ojp-atem-parser.json` | Deterministic local suite |
| Native tool smoke | 4/4 | `benchmarks/v0.3.0-rc3-native-smoke.json` | Five invocations, one sequential pair; four hand-written prompts naming the intended tool |

The baseline `SHA256SUMS` hashes the archived evidence files. The deterministic
test scripts overwrite their benchmark files with fresh timings when run; verify
the archived hashes before re-running if you need to preserve the original files.

## Deterministic checks

On a machine with the dependencies installed:

```sh
python scripts/test_ojp_compute.py
python scripts/test_ojp_tool_registry.py
python scripts/test_ojp_atem.py
```

The pure API safety tests do not require MLX:

```sh
python -m unittest tests.test_api tests.test_api_safety
```

The paging test creates a tiny random quantised model and requires Apple Silicon
MLX:

```sh
python -m unittest tests.test_paged
```

The release manifest test checks the source baseline hashes and public tree:

```sh
python -m unittest tests.test_release_manifest
python scripts/validate_public_repo.py
```

## Interpreting the results

- The integrated suite has 20 short prompts. Passing it does not establish general
  accuracy, long-form reasoning or production suitability.
- Adaptive reasoning comparison uses seven prompts and measures latency on the
  recorded host; it is sensitive to host load and is not a general speed guarantee.
- The deterministic suites exercise the compute engine, tool registry and parser
  independently of model weights.
- The native smoke suite has four hand-written prompts that explicitly name the
  intended tool. It checks basic tool execution, including one sequential pair,
  but not robust tool selection, injection resistance or long conversations.
- The checked-in native smoke JSON records a 56.95 s average for that archived run.
  The release manifest records 62.25 s from the manually observed terminal run.
- No independent comprehensive evaluation, adversarial security review or
  release-scale benchmark has been completed.
- v0.4.0 experiment results are incomplete, include unresolved internal data and
  are not part of this public release.
