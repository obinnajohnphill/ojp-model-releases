# OJP Vision 0.1.0 — Model Card

**Status:** verified on macOS arm64 (limited evaluation; not a from-scratch OJP model)
**Family:** OJP Model (OJP-distributed foundation)
**Foundation:** Qwen3-VL-2B-Instruct (`Qwen/Qwen3-VL-2B-Instruct`), Apache-2.0
**GGUF source:** `unsloth/Qwen3-VL-2B-Instruct-GGUF` @ `8dcb98e52a1d1d02dce9249e5ab15bae8121c666`
**Quantisation:** Q4_K_M language model + F16 multimodal projector
**Runtime:** OJP AI Engine (Ollama 0.40.25 `llama.cpp` runner) and llama.cpp `llama-server` v1.2.0 build 13368

OJP Applications Ltd did not train the foundation model. This is an
OJP-distributed model with an OJP system prompt, Modelfile, registry entry,
quantisation/provenance records and local evaluation.

## Files

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `Qwen3-VL-2B-Instruct-Q4_K_M.gguf` | 1107410624 | `858fcf2a39dc73b26dd86592cb0a5f949b59d1edb365d1dea98e46b02e955e56` |
| `Qwen3-VL-2B-mmproj-F16.gguf` | 819395232 | `cd5a851d3928697fa1bd76d459d2cc409b6cf40c9d9682b2f5c8e7c6a9f9630f` |
| `ojp-vision.Modelfile` | 764 | `facf20d7aa131f1aa5b10a4a76c51a8094696ff1c38f66a561dea1d648af59e5` |

## Installation in OJP AI Engine

Download both GGUF files and `ojp-vision.Modelfile` into one directory, then:

```sh
ollama create ojp-vision:0.1.0 -f ojp-vision.Modelfile
ollama show ojp-vision:0.1.0
```

Verified Ollama manifest digest: `9beb7b31f18142fb7e7faad348162fc7971aba097cbf3baa792ad3bccccc4c02` (size 1,926,806,401 bytes).
Ollama reports capabilities `tools`, `completion`, `vision`.

## Verified evaluation (macOS arm64, 18 GiB unified memory, Metal, llama.cpp server)

| Task | Input | Result | Latency | Decode rate |
| --- | --- | --- | ---: | ---: |
| Chart interpretation | Synthetic quarterly revenue bar chart | Q4 = 240 GBP thousands, Q4 highest — correct | 2.46 s | 8.12 tok/s |
| UI error screenshot | Synthetic application error dialog | Read E4012, message, 14:32 UTC, Retry YES — correct | 1.89 s | 22.16 tok/s |
| Website screenshot | OJP Work product page | OJP Work 2.4.0, macOS/Windows/Linux and downloads — correct | 8.49 s | 7.30 tok/s |
| Table extraction | Synthetic support-ticket table | Full JSON table extraction correct (all 5 rows) with explicit prompt; first one-line prompt was partial | 3.4 s | n/a |
| Ollama end-to-end | Synthetic chart image via `/api/chat` | Correct Q4 revenue and highest quarter | 6.63 s (3.58 s load) | 60.4 tok/s decode |

Peak observed RSS (llama.cpp server with 8192 context): ~3.1 GiB on Apple Silicon
unified memory. Measured only on macOS arm64; Windows, Linux, CPU-only, Android
and iOS execution, low-memory devices, concurrency, and broad visual benchmarks
were not verified.

## Limitations

- Small evaluation (synthetic charts/tables/screenshots and one real webpage).
- No OCR replacement claim; deterministic Poppler/Tesseract extraction remains
  the default for document ingestion.
- Not yet wired into OJP Work or OJP IDE image-input UIs; OJP AI Platform
  supports OpenAI-compatible vision chat routing when `ojp-vision:0.1.0` is
  installed and allowed, and fails safely when it is unavailable.
- No automatic download or installation; no OJP-managed hosted vision service.
