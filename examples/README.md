# Examples

## Deterministic checks only (no model load)

```bash
.venv/bin/python examples/quickstart.py --no-model
```

This imports the computational engine and tool registry directly and checks exact outputs. It needs no foundation weights.

## Full quick-start (loads the model)

```bash
.venv/bin/python examples/quickstart.py
```

The full example loads the foundation checkpoint and RC3 adapter, then runs one native tool-calling prompt. The first load takes time and memory; on the development machine (Apple M3 Pro, 18 GiB) native tool prompts averaged around a minute in the release smoke suite. Close other model servers and heavy applications first.

Expected answer: `391`, with a `calculate` tool invocation. Timings will vary.

## More command-line examples

See the Quick-start examples section in the repository [README](../README.md) and [INSTALLATION.md](../INSTALLATION.md).
