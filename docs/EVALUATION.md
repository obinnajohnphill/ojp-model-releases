## v0.3.1 cross-platform CLI evidence

All 30B measurements below are local engineering observations on an Apple M3 Pro
(arm64, 18 GiB unified memory, Metal), not independent benchmarks. Linux and
Windows CI hosts are natively verified with a pinned 19 MB `stories15M-q4_0.gguf`
transport smoke (Unicode path + CPU fallback) because they lack memory/disk for
the 30B `IQ2_M` model.

| Check | Result | Environment / notes |
|---|---|---|
| `IQ2_M` CLI inference | Answer `ready` to "Reply with the single word: ready." | macOS arm64 Metal with CI-built universal release binary; 18 completion tokens, 614 prompt tokens, 27.513 s wall time; llama-server 67.68 prompt tok/s, 9.21 generation tok/s; load 16.304 s |
| `IQ2_M` benchmark sample | 24 completion tokens in 11.174 s wall; llama-server 71.15 prompt tok/s (616 tokens), 9.29 generation tok/s | Same host and release binary; `--reasoning low --max-tokens 24`; response hit token limit; load 7.45 s |
| CPU fallback | Verified via tiny-model smoke with `--gpu-layers 0` and full 30B `IQ2_M` locally with `--gpu-layers 0` using the release binary: answer `ready`, 18 completion tokens, 614 prompt tokens, 98.943 s wall time, load 14.403 s, llama-server 10.25 prompt tok/s and 0.70 generation tok/s | The Apple M3 Pro CPU-only path is much slower than Metal; an earlier run under heavier load took 320.422 s, so timings vary widely by CPU, load and memory state and are not a performance guarantee |
| Deterministic CLI smoke | 8/8 checks passed | `ojp-model smoke --skip-runtime`: compute routes, tool registry, tool policy, reasoning policy, ATEM parser |
| Cross-platform unit/integration tests | 62 tests passed locally on macOS arm64 and natively in CI on Ubuntu 22.04, Ubuntu 24.04, macOS x86_64 and Windows x86_64 | Covers config/env, GGUF parsing, backend parsing/bridge, CLI commands, installer and packaging |
| Native runtime builds | macOS universal, Linux x86_64, Windows x86_64 | Pinned llama.cpp `1.2.0` build `13368` commit `7b923e60a`; source tarball SHA-256 verified |
| Native runtime smoke | Tiny model chat completion + Unicode path + CPU fallback on macOS arm64 (local), macOS x86_64 (`macos-15-intel`), Ubuntu 22.04/24.04 and Windows x86_64 (`windows-latest`) | Real `llama-server` requests through `smoke_backend.py` with pinned `stories15M-q4_0.gguf`; see CI run logs and evidence bundle |
| Installer/launcher/uninstall | Verified natively on all three platform keys: macOS arm64 local and x86_64 CI, Ubuntu 22.04/24.04 CI, Windows x86_64 CI | Runtime format/arch/checksum validation, POSIX/CMD/PowerShell launchers, clean uninstall and purge |
| Native `doctor` check | Verified on macOS arm64 local, macOS x86_64 CI, Ubuntu 22.04/24.04 CI and Windows x86_64 CI | Platform, runtime, templates, config, model warning and deterministic fast-path checks |
| GGUF quantisation registry | Only `IQ2_M` has full 30B inference evidence | Higher quantisations are pinned for download/verification only; performance and quality untested |
| GGUF LoRA adapter / MLX conversion | Not verified / not published | Existing RC3 MLX adapter remains unchanged |

See [CROSS_PLATFORM_CLI.md](CROSS_PLATFORM_CLI.md) for commands and platform
requirements. The RC3 baseline evidence below is preserved unchanged.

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
