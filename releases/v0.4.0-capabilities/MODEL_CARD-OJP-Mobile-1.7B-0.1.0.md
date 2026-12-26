# OJP Mobile 1.7B 0.1.0 — Model Card

**Status:** experimental OJP-distributed lightweight model for mobile-class
deployments. Not bundled in mobile applications yet; native Android/iOS runtime
integration and physical-device performance/battery/thermal verification remain outstanding.
**Foundation:** Qwen3 1.7B (`Qwen/Qwen3-1.7B-GGUF`), Apache-2.0
**OJP adaptation:** quantised by OJP from the official Q8_0 GGUF to Q4_K_M, with
OJP system prompt and packaging. OJP did not train or fine-tune the foundation model.
**File:** `OJP-Mobile-1.7B-Q4_K_M.gguf` — 1,107,414,400 bytes — SHA-256 `84500429af78adae9a189577ff3a62a7433a7bfb70db5ca53e65320aa3c45062`

## Verified evaluation (macOS arm64, llama.cpp server v1.2.0 build 13368, Metal, 8192 context)

| Task | Result | Latency | Rate |
| --- | --- | ---: | ---: |
| General QA (capital of France) | `Paris` | 0.12 s | 17.21 tok/s |
| Instruction (three primary colours) | `red,blue,green` — pass | 0.1 s | 59.26 tok/s |
| Summarisation | `OJP Work keeps documents and history on device, routes requests to verified models.` | 0.27 s | 63.64 tok/s |
| Structured JSON | valid JSON `{"city": "Paris", "country": "France"}` | 0.19 s | 69.25 tok/s |
| Arithmetic reasoning (bat and ball) | correct £0.05 | 1.58 s | 75.91 tok/s |
| Coding (second_largest) | returned Python code; basic case correct, duplicate edge case not handled | 0.73 s | 73.74 tok/s |
| Tool calling | valid `get_weather(city="London")` call | 0.44 s | 45.62 tok/s |

Server loading: 1.3 s; observed RSS 2097 MiB (Metal
unified memory buffers included; CPU-only and mobile RAM use not measured).
Load via `llama-server -m OJP-Mobile-1.7B-Q4_K_M.gguf --jinja --reasoning off` or an equivalent
llama.cpp mobile binding.

## Limitations

- Android/iOS applications do not yet include an on-device llama.cpp runtime or
  model download/manager UI; this release publishes the verified model artefact only.
- Single-run small evaluation; 1.7B passed general, instruction, concise summarisation, structured JSON, arithmetic reasoning and tool calling; duplicate-input edge case remains in coding.
- Physical-device memory, battery, thermal behaviour, download/update flows and
  cross-platform mobile execution are unverified. No OJP-managed hosted inference
  or automatic external fallback is provided.
