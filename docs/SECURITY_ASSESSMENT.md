# Security and reliability assessment (internal engineering review)

**Scope:** OJP Model v0.3.2-rc1 cross-platform CLI, local llama.cpp runtimes, GGUF
model handling, deterministic tool registry, configuration and installation code.

**Nature of review:** internal engineering assessment and regression testing by
OJP Applications Ltd. It is **not** an independent production security audit or
penetration test. No claim of immunity to prompt injection or malicious inputs is
made.

## Threat model summary

| Area | Finding / implementation | Regression coverage | Residual risk |
|---|---|---|---|
| Prompt injection (direct/indirect) | Model output is parsed as data; only explicit registered deterministic tools can execute. There is no shell, filesystem, network or HTTP tool in the registry. Tool arguments are validated and bounded. | `tests/test_streaming_security.py`, `tests/test_ojp_backend.py`, deterministic ATEM/registry suites | Ordinary natural-language prompt injection remains possible; users must not grant the model authority over consequential actions. |
| Unauthorised command execution | Registry contains only `calculate`, `calculate_percentage`, `reverse_string`, `count_characters`, `count_words`, `convert_case`; AST evaluator uses an allow-list and size/complexity bounds. | `tests/test_streaming_security.py`, `scripts/test_ojp_compute.py`, `scripts/test_ojp_tool_registry.py` | Model can still produce misleading text; no command execution path exists. |
| Unsafe filesystem access | CLI only reads configured model/template/prompt files and its own `OJP_HOME`; runtime archive extraction rejects absolute and `..` paths; model downloads use pinned repository URLs and SHA-256 verification. | `tests/test_ojp_install.py`, `tests/test_ojp_models.py`, `tests/test_streaming_security.py` | Users choosing `--model-path` point the process at a chosen local file. |
| Sensitive information exposure | Local server binds to `127.0.0.1` on an ephemeral port; no telemetry, cloud upload or credentials are used by the CLI. Secret/private-path scanner rejects tokens, keys and developer absolute paths in the source tree. | `scripts/security_scan.py`, `scripts/validate_public_repo.py`, `tests/test_release_manifest.py` | Prompts may contain sensitive content; the local log can record model output metadata. |
| Unexpected network access | Runtime download is explicit (`ojp-model download`) over HTTPS from the pinned Hugging Face URL; inference uses loopback HTTP only. Server binds `127.0.0.1` and does not expose to LAN. | `tests/test_ojp_backend.py`, `tests/test_ojp_models.py` | System `llama-server` on PATH is outside bundled runtime control. |
| Malicious/malformed GGUF | GGUF parser validates magic, version, metadata string lengths, array bounds, nesting depth and architecture (`muse-glimmer`); size/SHA-256 checked for registry models; malformed inputs rejected cleanly. | `tests/test_ojp_models.py`, `tests/test_streaming_security.py` | Upstream llama.cpp parses the full tensor data; use pinned runtime and verified models only. |
| Resource exhaustion | Profiles bound context/KV cache; `parallel=1`; max token/timeouts configured; process startup timeout and graceful `SIGTERM`/kill cleanup; invalid requests do not crash the server. | `tests/test_ojp_backend.py`, `tests/test_streaming_security.py`, benchmark reliability checks | Large contexts and hosts with insufficient RAM can still swap or OOM; 16 GiB 30B support is not assumed. |
| Dependency vulnerabilities | Cross-platform CLI is Python standard-library only. Optional RC3 MLX dependencies remain pinned in `requirements.txt`; no new runtime Python dependencies were added. | Local `pip-audit -r requirements.txt` run on 25 December 2026: 39 dependencies audited, 0 vulnerabilities reported; local security scan: 0 findings | Upstream llama.cpp is pinned to a verified archive; future CVEs require re-pinning and rebuild. |
| CPU/GPU backend confusion | Runtime metadata records architecture, required ISA features and backend; incompatible variants are rejected before launch with a diagnostic; GPU initialisation failure falls back to a compatible CPU variant when bundled. | `tests/test_ojp_cpu_gpu.py` | Unverified GPU drivers/hardware remain untested; no GPU acceleration is advertised without hardware verification. |

## Tool permission boundary

- The CLI does not have an arbitrary shell, arbitrary filesystem access or network tool.
- The six deterministic tools are local, pure computations and string operations.
- Model-generated tool requests are validated against the fixed registry; unknown
  tools fail closed (`Invalid or unsupported tool request`).
- Tool results are returned to the model as data, not as executable instructions.
- The loopback HTTP API starts only for the lifetime of a CLI command and binds to
  `127.0.0.1`.

## Validation commands run in this release cycle

```sh
python scripts/security_scan.py
python scripts/validate_public_repo.py
python -m unittest tests.test_streaming_security tests.test_ojp_models \
  tests.test_ojp_install tests.test_ojp_cpu_gpu
python scripts/audit_quantisations.py --local-dir <models-dir> --full-hash --json
pip-audit -r requirements.txt   # where installable; result summarised in release report
```

## Limitations

- Internal engineering testing only; not an independent audit.
- Prompt injection remains possible at the natural-language level.
- Malicious GGUF tensor payloads are ultimately parsed by pinned upstream
  llama.cpp; only structural header checks are implemented in the CLI.
- Windows Authenticode signing is not requested; checksum verification and
  SmartScreen limitations are documented in the release notes.
