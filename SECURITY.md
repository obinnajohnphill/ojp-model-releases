# Security policy

## Supported versions

| Version | Status | Security support |
|---|---|---|
| `v0.3.2-rc1` | Experimental cross-platform CLI pre-release | Best-effort fixes only |
| `v0.3.1` | Experimental cross-platform CLI pre-release | Best-effort fixes only |
| `v0.3.0-rc3` | Experimental MLX pre-release | Best-effort fixes only |
| `v0.4.0` | Unreleased, evaluation incomplete | Not supported |

No release is production-approved. OJP Model is experimental local research
software and has not received an independent production security audit.

For the v0.3.2-rc1 internal security assessment, threat model summary and
regression-test references see [docs/SECURITY_ASSESSMENT.md](docs/SECURITY_ASSESSMENT.md).
It is an internal engineering review, not an independent production audit.

## Reporting a vulnerability

Do not disclose suspected vulnerabilities in a public issue. Use GitHub private
vulnerability reporting on the affected repository:

- Source repository: <https://github.com/obinnajohnphill/ojp-model/security/advisories/new>
- Releases repository: <https://github.com/obinnajohnphill/ojp-model-releases/security/advisories/new>

If private reporting is unavailable, contact OJP Applications Ltd through
<https://ojpapps.com/> and request a private disclosure channel. Include the
affected version, reproduction steps, impact and any suggested mitigation. Avoid
attaching secrets, personal data or restricted datasets.

## Security model and limitations

- The standalone API (`scripts/ojp_api.py`) is an experimental loopback gateway.
  It is intended to bind to loopback only and must not be exposed publicly or
  placed behind a public reverse proxy.
- The cross-platform CLI starts a local `llama-server` child process bound to
  `127.0.0.1` on an ephemeral port for the lifetime of a command. It downloads
  foundation GGUF weights only from the pinned upstream URLs and verifies their
  size and SHA-256 before use. The bundled runtimes were built from a pinned
  llama.cpp source archive verified by SHA-256; verify release `SHA256SUMS`
  before running any downloaded binary.
- The API validates request size, roles, fields, control markers and capacity, and
  runs requests one at a time with a timeout. Ordinary natural-language prompt
  injection remains possible and is not fully mitigated.
- The model is not a security boundary. Tool outputs are data, not instructions;
  deterministic tools are restricted to the registered computational operations.
- Never put credentials, API keys, private keys, personal data or confidential
  documents into prompts or commit them to the repository. Releases should contain
  no credentials or local private paths.
- Foundation weights are not distributed. Verify checksums from the trusted release
  manifest before running any asset.
- Report suspected credential exposure immediately; rotate affected credentials
  before removing public artefacts.
