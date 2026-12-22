#!/usr/bin/env python3
"""Minimal OJP Model v0.3.0-RC3 example.

Run from the repository root after installation:

    .venv/bin/python examples/quickstart.py
"""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from ojp_compute import evaluate_expression, reverse_string
from ojp_tool_registry import execute_tool


def deterministic_examples() -> None:
    assert evaluate_expression("17 * 23") == 391
    assert reverse_string("OJP") == "PJO"
    result = execute_tool("calculate", {"expression": "17 * 23"})
    assert result["ok"] is True
    assert result["result"] == 391
    print("Deterministic checks passed (no model load required).")


def model_example() -> None:
    from ojp_inference import load_ojp
    from ojp_runtime_rc3_optimised import ask_rc3

    model, tokenizer = load_ojp("rc1", 0.25)
    result = ask_rc3(
        model,
        tokenizer,
        "Use the calculate tool to compute 17 * 23. Return only the resulting number.",
        reasoning="low",
        max_tokens=256,
        fast_path=False,
        enable_tools=True,
    )
    print("Answer:", result["answer"])
    print("Tool calls:", [call["name"] for call in result["tool_calls"]])
    print("Completed:", result["completed"])
    print("Seconds:", round(result["seconds"], 2))


if __name__ == "__main__":
    deterministic_examples()
    if "--no-model" not in sys.argv:
        model_example()
