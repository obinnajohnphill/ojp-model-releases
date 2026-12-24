# Compatibility

## v0.3.1 cross-platform CLI

| Component | Native-verified / supported | Notes |
|---|---|---|
| macOS universal | arm64 verified locally on Apple M3 Pro (macOS 27.2.1, Metal); x86_64 verified natively on GitHub `macos-15-intel` | Universal Mach-O binary `[x86_64, arm64]`, minimum macOS 12.0; Metal embedded and enabled on Apple Silicon; CPU fallback verified |
| Linux x86_64 | Built natively on Ubuntu 22.04; runtime smoke, CLI install/doctor/uninstall verified natively on Ubuntu 24.04 | ELF x86_64, x86-64-v3 CPU required (AVX2/FMA/F16C/BMI2); no CUDA/Vulkan |
| Windows x86_64 | Built, tiny-model smoke-tested and CMD/PowerShell launcher-tested natively on `windows-latest` | PE x86_64, static MSVC runtime, x86-64-v3 CPU required; Unicode path bridge verified in native smoke; no CUDA/Vulkan |
| Python | 3.10+ standard library only; 3.12 verified in CI and locally | No third-party Python packages required for the CLI |
| Runtime | Pinned llama.cpp `v1.2.0`, build `13368`, commit `7b923e60af99239b876f33c192b736623ab573cf` | Source tarball SHA-256 verified before native build |
| Foundation model | Muse Glimmer 1.5 30B GGUF from `mradermacher/Muse-Glimmer-1.5-30B-i1-GGUF` | Download-on-demand, pinned size/SHA-256; not bundled |
| Quantisation with full inference evidence | `IQ2_M` (`Muse-Glimmer-1.5-30B.i1-IQ2_M.gguf`, 9,845,178,944 bytes, SHA-256 `3fe4635089eecfee05275f76d68f40507c670dfbc8fe1979a29c257e18b505bc`) | Verified locally on macOS arm64 with Metal and CPU fallback; other pinned quantisations are download-verifiable only |
| LoRA adapter | Existing RC3 MLX-LM adapter preserved | GGUF LoRA adapter and MLX-to-GGUF conversion are not published or verified |

### Not verified or not built in v0.3.1

| Configuration | Status |
|---|---|
| Windows ARM64, Linux ARM64 | Not built; unsupported by the bundled runtimes |
| CUDA / Vulkan GPU acceleration | Disabled at build time; not tested |
| Full 30B inference on Linux/Windows CI | Not run; hosted runners have insufficient memory/disk. Native CI verifies the runtime with the pinned tiny GGUF smoke model plus CPU fallback |
| Windows 10 itself | Not separately tested; CI used `windows-latest`; minimum is documented as Windows 10/11 x86_64 |
| Higher GGUF quantisations (`IQ1_M`, `IQ2_XS`, `IQ2_S`, `IQ3_M`, `Q3_K_M`, `Q4_K_M`, `Q5_K_M`) | Pinned for download/verification; not inference-tested for quality or speed |
| GGUF LoRA adapter / converted MLX adapter | Not verified; not published |
| ROS/ARM/PowerPC/32-bit platforms | Unsupported |
| Hosts below 18 GiB RAM/unified memory for 30B IQ2_M | Not verified; ~9.2 GiB model plus buffers may cause memory pressure |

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
