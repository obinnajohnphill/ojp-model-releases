# OJP Mobile 0.6B 0.1.0 — Model Card

**Status:** experimental OJP-distributed lightweight model for mobile-class
deployments. Not bundled in mobile applications yet; native Android/iOS runtime
integration and physical-device performance/battery/thermal verification remain outstanding.
**Foundation:** Qwen3 0.6B (`Qwen/Qwen3-0.6B-GGUF`), Apache-2.0
**OJP adaptation:** quantised by OJP from the official Q8_0 GGUF to Q4_K_M, with
OJP system prompt and packaging. OJP did not train or fine-tune the foundation model.
**File:** `OJP-Mobile-0.6B-Q4_K_M.gguf` — 396,710,272 bytes — SHA-256 `73d9417070fa43e6f24f227b2f178409b1d780da75dc1a77005596b20defdc92`

## Verified evaluation (macOS arm64, llama.cpp server v1.2.0 build 13368, Metal, 8192 context)

| Task | Result | Latency | Rate |
| --- | --- | ---: | ---: |
| General QA (capital of France) | `Paris.` | 0.07 s | 40.82 tok/s |
| Instruction (three primary colours) | `a, b, c` — fail (returned placeholders) | 0.07 s | 84.3 tok/s |
| Summarisation | `OJP Work organizes customer data and routes requests to verified models.` | 0.13 s | 119.44 tok/s |
| Structured JSON | valid JSON `{
  "city": "Paris",
  "country": "France"
}` | 0.14 s | 146.98 tok/s |
| Arithmetic reasoning (bat and ball) | incorrect £0.10 | 0.7 s | 138.08 tok/s |
| Coding (second_largest) | returned Python code; logic errors on short/duplicate inputs | 0.34 s | 135.86 tok/s |
| Tool calling | valid `get_weather(city="London")` call | 0.22 s | 90.53 tok/s |

Server loading: 1.04 s; observed RSS 1426 MiB (Metal
unified memory buffers included; CPU-only and mobile RAM use not measured).
Load via `llama-server -m OJP-Mobile-0.6B-Q4_K_M.gguf --jinja --reasoning off` or an equivalent
llama.cpp mobile binding.

## Limitations

- Android/iOS applications do not yet include an on-device llama.cpp runtime or
  model download/manager UI; this release publishes the verified model artefact only.
- Single-run small evaluation; 0.6B failed primary-colour instruction and arithmetic reasoning, so it is only suitable for low-stakes fast completions.
- Physical-device memory, battery, thermal behaviour, download/update flows and
  cross-platform mobile execution are unverified. No OJP-managed hosted inference
  or automatic external fallback is provided.
