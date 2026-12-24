# Security policy

## Scope

This policy covers the OJP Model release repositories and their distributed artefacts, including the preserved v0.3.0-RC3 MLX adapter/runtime and the v0.3.1-RC1 cross-platform CLI, bundled llama.cpp runtimes, deterministic computational engine, tool registry, ATEM parser, configuration, documentation and installation scripts.

OJP Model is an **experimental public pre-release**. It has not undergone a production security audit, penetration test or threat model. Do not deploy it as a production service or expose it to untrusted networks.

## Supported versions

| Version | Status | Security support |
|---|---|---|
| v0.3.1-RC1 | Experimental cross-platform CLI pre-release | Best-effort triage of reports |
| v0.3.0-RC3 | Experimental MLX public pre-release | Best-effort triage of reports |
| v0.3.0-RC2 and earlier | Internal | Not supported |
| v0.4.0 | Internal research | Not released; not supported |
| Earlier Ollama builds (`ojp-model:0.2.0` and related tags) | Not RC3 | Not supported |

There is no long-term support commitment for a pre-release. Security fixes, if any, will be documented in the changelog and released as a new pre-release or version. No release will be overwritten in place.

## Cross-platform CLI notes

- The v0.3.1-RC1 CLI starts a local `llama-server` child process bound to `127.0.0.1` on an ephemeral port for the lifetime of a command.
- It downloads foundation GGUF weights only from the pinned upstream URLs and verifies their size and SHA-256 before use.
- The bundled runtimes were built from a pinned llama.cpp source archive verified by SHA-256. Verify release `SHA256SUMS` before running any downloaded binary.
- No desktop application or production network service is supplied.

## Reporting a vulnerability

Do **not** open a public GitHub issue for a security vulnerability.

Use GitHub's private vulnerability reporting on the release repository:

[**Report a security vulnerability privately**](https://github.com/obinnajohnphill/ojp-model-releases/security/advisories/new)

Please include:

- A clear description of the issue and its impact.
- The affected version, file or component.
- Reproduction steps or a proof of concept, if safe to share.
- Your environment: macOS version, Apple Silicon chip, Python, MLX and MLX-LM versions.
- Whether the issue is already public or known to others.
- Any suggested mitigation.

Do not include credentials, private keys, personal data or confidential third-party information. If you need to share sensitive evidence, ask for a private channel first.

## What to expect

- We aim to acknowledge a report within a reasonable period.
- We will investigate and may ask for clarification or a minimal reproduction.
- We will agree a disclosure timeline with you where practicable.
- We will credit reporters in the advisory or release notes unless you prefer otherwise.
- We do not offer a bug bounty or payment; the project operates at zero additional financial cost.

Please give us a reasonable opportunity to fix the issue before public disclosure. We will not take legal action against good-faith security research that respects this policy, avoids privacy violations and does not degrade service.

## Security model and known risks

### Local-only runtime

The RC3 CLI and Python library do not open a network listener. They load local files and execute six bounded local tools. The experimental loopback API in the private v0.4.0 tree is not part of this release.

### Prompt injection

The runtime treats tool outputs as data, parses the ATEM protocol and validates arguments. Ordinary language prompt injection remains possible. A user or retrieved document can attempt to influence the model's answer or tool selection. Do not give the model authority over consequential actions, secrets or untrusted networks.

### Tool execution

The deterministic engine uses Python's AST with an explicit operator allow-list and bounded expression lengths, numbers and complexity. It does not execute arbitrary code. The six registered tools perform arithmetic and string operations with type and length validation. This reduces risk but does not make the overall system safe against misuse, resource exhaustion or logic errors.

### Model output

The model can produce incorrect, insecure or misleading text. It is not validated for high-stakes domains. Verify outputs independently. Do not use the model for medical, legal, financial, employment, housing, credit or safety-critical decisions.

### Memory and denial of service

Loading the approximately 9.23 GiB foundation can cause memory pressure or swap on 16 GiB machines. A user-controlled prompt can also consume tokens up to the configured limit. Run the model locally with appropriate resource limits and do not expose it as a shared service.

### Supply chain

Dependencies are pinned in `requirements.txt` and recorded in `verified-environment.txt`. Release files are covered by `SHA256SUMS`. The foundation checkpoint is covered by `BASE.sha256`. Verify both before use. Install into a dedicated virtual environment. Review the upstream licences and the Muse Glimmer Usage Policy.

### Credentials and secrets

Do not place credentials, API keys, private keys, personal data or confidential material in prompts, logs, training data or repository files. The release repository contains no credentials. If you discover a credential in the repository or a release asset, report it privately immediately.

### Model weights and files

The adapter is a safetensors file loaded with MLX-LM. Treat model files from untrusted sources as untrusted input. Download release assets only from the official release repository and verify their SHA-256 checksums.

## Security best practices for users

- Run only on a trusted local machine.
- Use a dedicated virtual environment.
- Verify `SHA256SUMS` and `BASE.sha256` before running.
- Do not expose the CLI, Python API or any wrapper to untrusted networks.
- Do not pass secrets or confidential data in prompts.
- Treat tool outputs and retrieved text as untrusted data.
- Keep macOS, Python and dependencies patched.
- Review the Muse Glimmer Usage Policy and your own legal and regulatory obligations.
- Report suspected vulnerabilities privately.

## Out of scope

The following are generally out of scope for this policy unless they demonstrate a specific security impact in the RC3 release:

- Model hallucinations, incorrect answers or low-quality technical content.
- The known limitations documented in [`MODEL_CARD.md`](MODEL_CARD.md) and [`COMPATIBILITY.md`](COMPATIBILITY.md).
- Vulnerabilities in upstream projects (report them to the upstream maintainers; we can help coordinate where appropriate).
- Issues that require an already-compromised local account or physical access.
- Social engineering, spam or denial-of-service against third-party services.
- The private v0.4.0 development tree, which is not part of this release.

## Attribution and thanks

Responsible disclosure helps protect users of experimental local AI systems. Thank you for taking the time to report issues privately.
