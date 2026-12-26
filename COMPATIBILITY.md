# Compatibility

## v0.3.2-rc1 cross-platform CLI

Verification levels are explicit: **native hardware**, **container/emulated
userspace**, **build-verified only** or **download-verified only**.

| Component | Verification status | Notes |
|---|---|---|
| macOS universal (Apple Silicon arm64) | Native hardware verified locally on Apple M3 Pro (macOS 27.2.1, 18 GiB) | Metal + CPU fallback, full 30B `IQ2_M` inference, profiles, streaming, multi-turn, invalid-input recovery and clean unload; universal Mach-O `[x86_64, arm64]`, minimum macOS 12.0 |
| macOS universal (Intel x86_64) | Build-verified only in this cycle | Universal x86_64 slice inherited from the v0.3.1 runtime (native Intel runner smoke/install verification previously recorded); no native Intel hardware was available for 30B inference in this cycle |
| Linux x86_64 | **Native x86-64 hardware verified (26 December 2026)** on a GitHub `ubuntu-latest` runner (~4 vCPU, 16 GiB RAM, no swap): v0.3.2-rc1 public package install, full IQ2_M SHA-256 verification, and CPU-only `ojp-model ask --profile low-memory --backend cpu` returned `"ready"` in 207.9 s wall; max RSS 9,888,788 KiB, 0 swaps. Earlier container/translated evidence retained for build/variant checks. | Bundled CPU variants: `baseline` (SSE2), `x86-64-v2` (SSSE3/SSE4.1/SSE4.2/POPCNT), `x86-64-v3` (AVX2/FMA/F16C/BMI2); automatic feature detection and incompatible-CPU diagnostics; built on Ubuntu 22.04 glibc 2.35; `--version`/doctor/smoke exercised in x86_64 Ubuntu containers; full 30B evidence labelled separately where translated |
| Windows x86_64 | Build-verified + tiny smoke/launcher checks inherited from v0.3.1; native 30B inference still not verified | PE x86_64, static MSVC runtime, `x86-64-v3` only (no Windows baseline variant built); Unicode path bridge and install/doctor/launcher checks previously native-verified on `windows-latest`; Windows 10/11 30B hardware verification pending |
| Windows ARM64, Linux ARM64 | Unsupported/unbuilt | No native ARM64 distributions |
| Python | 3.10+ standard library only; 3.12 verified locally; 3.10.12 exercised on Ubuntu 22.04 x86_64 | No third-party Python packages required for the CLI |
| Runtime | Pinned llama.cpp `v1.2.0`, build `13368`, commit `7b923e60af99239b876f33c192b736623ab573cf` | Source tarball SHA-256 verified; MIT licence included |
| Foundation model | Muse Glimmer 1.5 30B GGUF from `mradermacher/Muse-Glimmer-1.5-30B-i1-GGUF` | Download-on-demand, pinned size/SHA-256; not bundled; `muse-glimmer` architecture checked |
| Quantisations | Only `IQ2_M` has full validated 30B OJP-template inference evidence; `IQ1_M` model load/token generation was tested but its OJP structured output failed parsing (degraded quality); other pinned entries download/verification only | Registry includes `IQ1_M`, `IQ2_XS`, `IQ2_S`, `IQ2_M`, `IQ3_M`, `Q3_K_M`, `Q4_K_M`, `Q5_K_M` and upstream `Q6_K`; `Q8_0` is not published upstream |
| GPU acceleration | Metal on Apple Silicon verified; CUDA/Vulkan/ROCm/SYCL build-supported but not published as verified | `ojp_gpu.py` probes `--list-devices`/vendor tools; automatic CPU fallback when GPU backend absent/fails; no CUDA/Vulkan runtime advertised as verified without hardware testing |
| LoRA adapter | Existing RC3 MLX-LM adapter preserved | GGUF LoRA adapter and MLX-to-GGUF conversion are not published or verified |

### Not verified / unsupported in v0.3.2-rc1

| Configuration | Status |
|---|---|
| Native Windows 10/11 or native Intel macOS 30B inference | Not verified in this cycle — native Linux x86_64 CPU-only 30B inference is now verified (see above); Windows/Intel macOS, GPU and 16 GiB remain unverified |
| Windows 10 vs Windows 11 separate matrix | Not separately tested; prior runtime verification used `windows-latest` (Windows Server 2025); Windows 10 wording remains build-verified only |
| Windows/Linux ARM64 | Not built or verified; no x86 emulation is described as native ARM64 |
| NVIDIA CUDA, AMD ROCm, Intel/Vulkan GPU inference | Build flags exist; no verified GPU memory/driver test; CPU fallback remains |
| AVX-only and AVX-512 runtime binaries | Build profiles exist; not published as verified binaries without hardware execution evidence |
| Windows baseline/v2 CPU variants | Only x86-64-v3 runtime inherited from v0.3.1; baseline/v2 Windows variants require a native Windows toolchain build and verification |
| 16 GiB host for 30B IQ2_M | Not empirically verified; 18 GiB unified memory verified on Apple Silicon; 16 GiB remains unverified and the 30B IQ2_M model is ~9.2 GiB on disk |
| Higher quantisations beyond IQ2_M | `IQ1_M` load/generation is degraded and failed OJP structured-response parsing; other quantisations are pinned/download-verified only |
| Generic Linux distribution guarantee | Only Ubuntu 22.04 build baseline and Ubuntu 22.04/24.04 x86_64 container checks performed; Debian/Fedora and others unverified |
| GGUF LoRA adapter / converted MLX adapter | Not verified; not published |
| ROS/ARM/PowerPC/32-bit platforms | Unsupported |
| Authenticode signing for Windows | Not requested; unsigned founder-approved distribution with SHA-256/SmartScreen documentation |

## RC3 MLX baseline (preserved)

## Supported configuration

| Component | Tested / supported |
|---|---|
| Platform | macOS on Apple Silicon with Metal |
| Host used for verification | Apple M3 Pro, 18 GiB unified memory |
| Python | 3.12.7 verified |
| MLX | 0.33.0 |
| MLX Metal | 0.33.0 |
| MLX-LM | 0.32.2 |
| Transformers | 5.27.1 |
| Safetensors | 0.8.0 |
| NumPy | 2.5.5 |
| Foundation | Community `oQe` mixed-precision MLX text checkpoint of Meta Muse Glimmer 1.5 30B |
| Adapter | OJP Model v0.3.0-rc1 LoRA, rank 4, strength 0.25 |
| Runtime | `scripts/ojp_runtime_rc3_optimised.py` |

The exact verified transitive environment is recorded in
`verified-environment.txt` inside the release kit.

## Not verified or not supported

| Configuration | Status |
|---|---|
| Linux, Windows or CUDA | Not supported or verified |
| Non-Apple Silicon hardware | Not supported |
| Ollama | No verified RC3 Ollama artefact exists; earlier Ollama smoke runs used an older baseline and are not RC3 evidence |
| GGUF / llama.cpp conversion | Not verified; MLX-LM conversion paths did not pass parity checks for the RC3 configuration |
| Merged or requantised adapter | Not verified; distribute and run the unfused adapter with the exact base |
| Standalone API in production | Experimental loopback gateway only; mock tests and one live smoke, not a production server |
| v0.4.0 | Evaluation incomplete; not released |
| 16 GiB hosts | Not verified for this RC3 configuration; the verified host had 18 GiB unified memory and experienced pressure risks |
| Non-English use | Not evaluated |

## Base checkpoint compatibility

The release kit does not include foundation weights. It expects a separately
obtained MLX checkpoint matching the upstream Muse Glimmer 1.5 30B community
`oQe` mixed-precision quantisation at the path
`training/checkpoints/muse-glimmer-oqe`. The kit's `BASE.sha256` records the file
hashes of the verified checkpoint. Use `shasum -a 256 -c BASE.sha256` before
loading.

The upstream licence is Apache 2.0 and the upstream Muse Glimmer Usage Policy
applies. See [NOTICE](NOTICE) and [third_party/](third_party/) for attribution and
notices. OJP Applications Ltd does not redistribute the foundation model.

## Resource notes

- The quantised base is about 9.23 GiB on disk and resident in memory during
  normal inference.
- Inference buffers and the OS can push an 18 GiB host into memory pressure when
  other applications are active.
- Low-memory streaming experiments are research utilities and can be very slow;
  they are not an interactive deployment path.
- The loopback API enforces request limits and one-at-a-time local worker
  execution. It is not hardened for public exposure.


## Update 26 December 2026 — native Linux x86_64 CPU-only 30B verification

- Environment: GitHub `ubuntu-latest` native x86_64 runner, Intel/AMD CPU with AVX2/FMA/F16C/BMI2, 15.99 GiB RAM, no swap, no GPU.
- Artefacts: immutable `v0.3.2-rc1` public source package + `ojp-runtime-linux-x86_64.zip`; IQ2_M GGUF downloaded and full SHA-256 verified (`3fe4635089eecfee05275f76d68f40507c670dfbc8fe1979a29c257e18b505bc`, 9,845,178,944 bytes).
- Command: `ojp-model ask "Reply with the single word: ready" --profile low-memory --backend cpu --request-timeout 600 --startup-timeout 600 --json`.
- Result: answer `ready`; elapsed 207.903 s; model load 4.516 s; 613 prompt tokens / 65 completion tokens; max RSS 9,888,788 KiB; 0 swaps. Workflow evidence: `ojp-work-releases` run 52015888941 (public log/artifacts).
- Still unverified: Windows 10/11 30B inference, Intel macOS 30B, 16 GiB hosts, CUDA/Vulkan/ROCm/SYCL GPU acceleration, Windows/Linux ARM64, and RC3 LoRA-to-GGUF conversion/parity. The GGUF path still does not apply the RC3 adapter.
