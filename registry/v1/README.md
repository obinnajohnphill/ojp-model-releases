# OJP Model ecosystem registry v1

`ojp-model-registry.json` is the shared, signed model registry consumed by OJP
Work, OJP IDE and OJP AI Platform. It contains only verified OJP Model-family
deployments (OJP-adapted, OJP-distributed or OJP fine-tuned pre-releases) and
records provenance, licensing, capabilities, hardware requirements, runtime
references, integrity digests and measured performance evidence.

- **Registry version:** `2026.12.26.1`
- **Schema:** `1.0`
- **Signature:** detached Ed25519 signature over the exact JSON bytes in
  `ojp-model-registry.json.sig` (base64)
- **Public key:** `lVs/G3GoZLr1EoE6v6iG+MxjHMqS2cCIOeRSPzw3R04=` (same pinned
  OJP release update key embedded in OJP Work; private key never enters a
  repository, application bundle or release asset)
- **Versioned updates:** publish a newer signed registry at the stable HTTPS
  URL `https://ojpapps.com/ojp-model/registry.json` with `.sig`; products verify
  the signature and registry policy before using a newer version.

Policy enforced by the registry and every consuming product:

- `ojp-auto` is the default selection.
- Automatic selection and fallback are OJP Model family only.
- External providers require explicit user consent, are disabled by default and
  never participate in automatic routing or fallback.
- No verified OJP vision model is available; image/visual requests fail safely
  rather than calling an external provider.
- `ojp-embedding-0.1.0` is an OJP-distributed BAAI BGE-M3 foundation model (MIT)
  and is explicitly labelled as such.
- `ojp-ai-model-0.8.0` is an OJP-adapted Qwen3 8B release (Apache-2.0);
  `ojp-model-v0.3.2-rc1` is an experimental OJP Model pre-release based on Muse
  Glimmer 1.5 30B IQ2_M (Apache-2.0 + usage policy). The GGUF/llama.cpp path
  does not apply the RC3 LoRA adapter; RC3 adapter evidence remains preserved on
  v0.3.0-rc3.

Verify the bundled copy:

```bash
python3 scripts/verify_ecosystem_registry.py registry/v1/ojp-model-registry.json
```

Measured performance in the registry records the local Ollama benchmark run on
26 December 2026 (macOS arm64, Apple Silicon, 18 GiB unified memory) plus the
official release evidence. Routing decisions and hardware constraints are
derived from those measurements, not assumed capabilities.
