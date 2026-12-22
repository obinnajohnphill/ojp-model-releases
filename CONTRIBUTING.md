# Contributing to OJP Model

OJP Model is an experimental public pre-release by OJP Applications Ltd. Contributions, bug reports, documentation corrections and reproducible compatibility reports are welcome.

The development repository is [obinnajohnphill/ojp-model](https://github.com/obinnajohnphill/ojp-model) (private; access by request). The release repository is [obinnajohnphill/ojp-model-releases](https://github.com/obinnajohnphill/ojp-model-releases). Use the release repository for issues about the published v0.3.0-RC3 artefacts.

## Ways to contribute

- Report a reproducible bug or installation problem.
- Improve documentation, examples or error messages.
- Add a deterministic test for the computational engine, tool registry or ATEM parser.
- Report a compatibility result with a specific macOS, chip, memory and dependency configuration.
- Propose a focused improvement to the runtime or reasoning policy.
- Review licence and attribution notices for accuracy.

## Before you contribute

Please read:

- [`README.md`](README.md)
- [`MODEL_CARD.md`](MODEL_CARD.md)
- [`COMPATIBILITY.md`](COMPATIBILITY.md)
- [`SECURITY.md`](SECURITY.md)
- [`licenses/Muse-Glimmer-Usage-Policy.md`](licenses/Muse-Glimmer-Usage-Policy.md)

OJP Model is an experimental pre-release. Do not describe it as production-ready, v1.0.0, comprehensively independently validated or trained entirely from scratch. Do not present an earlier Ollama build as containing the RC3 adapter.

## Ground rules

1. **No confidential material.** Do not include credentials, API keys, private keys, personal data, confidential business information or third-party material with unresolved redistribution rights.
2. **No datasets.** Do not add training datasets, evaluation datasets, legacy specialist drafts or review registers to the public release repository. The RC3 training data is not distributed.
3. **No foundation weights.** Do not commit foundation checkpoints, merged models or GGUF conversions to the release repository. Use GitHub Releases for verified distribution assets and document any proposed new asset in an issue first.
4. **Evidence over assertion.** If you claim a capability, performance improvement or regression, include the command, configuration, raw output and limitations. Small samples must be labelled as small samples.
5. **Keep it small.** Prefer focused changes with a clear rationale. Do not mix unrelated refactoring with a bug fix.
6. **British English.** Use British English in documentation, comments and user-facing text (for example, "optimise", "behaviour", "licence").
7. **No hype.** Follow OJP's voice: precise, measured and evidence-led. Avoid "revolutionary", "world-class", "cutting-edge" or unsupported competitive claims.
8. **Licence compatibility.** By contributing, you agree that your contribution is licensed under the Apache License 2.0 and that you have the right to submit it. Do not contribute code or content you do not have the right to license.
9. **Security.** Do not open public issues for security vulnerabilities. Use the process in [`SECURITY.md`](SECURITY.md).

## Reporting bugs and installation problems

Open an issue in the [release repository](https://github.com/obinnajohnphill/ojp-model-releases/issues) with:

- OJP Model version (`v0.3.0-RC3`).
- macOS version and Apple Silicon chip.
- Unified memory.
- Python version and `pip freeze` output (redact anything sensitive).
- The exact command and options.
- The full error or diagnostic output.
- Whether `./scripts/verify.sh` passes.
- Whether the foundation checkpoint matches `BASE.sha256`.

Please do not paste secrets, private prompts or confidential data. If the issue is security-sensitive, use private vulnerability reporting instead.

## Proposing a change

1. Open an issue describing the problem and the proposed change, unless it is a trivial documentation correction.
2. Fork the development repository and create a focused branch.
3. Make the smallest change that solves the problem.
4. Run the deterministic tests:

   ```bash
   ./scripts/verify.sh --skip-foundation
   ```

5. If you change runtime behaviour, include a before/after comparison with identical prompts, settings and environment. Record the machine, memory, MLX and MLX-LM versions.
6. Update the documentation and, if the change affects a release, the changelog and manifest.
7. Open a pull request with a clear description, test evidence and risks.

Pull requests that add datasets, credentials, unlicensed material, foundation weights or unverified benchmark claims will not be accepted.

## Testing expectations

At a minimum, run the deterministic verification:

```bash
./scripts/verify.sh --skip-foundation
```

This runs the release checksum verification, Python compilation and the computational engine, tool registry and ATEM parser tests.

For runtime changes, also run a small generation with `--diagnostics` and report:

- Model and adapter strength.
- Reasoning level.
- Maximum tokens and tool setting.
- Finish reason, token count and elapsed time.
- Whether the final answer was verified as completed.

Do not commit generated benchmark files that overwrite the verified RC3 evidence unless the change is part of a new versioned release.

## Review and release process

The maintainer reviews contributions for correctness, licensing, security, documentation and evidence. A contribution does not guarantee inclusion in a release. Release decisions are recorded in the changelog and release manifest.

Future releases should be built with `scripts/release.sh` and published through the `ojp-model-releases` repository. The release workflow requires successful checksum, test and manifest validation before publication.

## Code of conduct

Be respectful, specific and constructive. Disagree with evidence, not people. Do not harass, discriminate or share private information. The maintainer may remove content or close discussions that violate these expectations.

## Questions

For general questions about OJP Model, open a discussion or issue in the release repository. For company information, visit [https://ojpapps.com/](https://ojpapps.com/).
