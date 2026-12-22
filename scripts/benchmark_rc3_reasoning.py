import json
from pathlib import Path

from ojp_inference import load_ojp
from ojp_runtime_rc3 import ask_rc3

TESTS = [
    ("What is your model name?", "OJP Model"),
    (
        "Return only the British spelling of optimization.",
        "optimisation"
    ),
    (
        "Return only the British spelling of behavior.",
        "behaviour"
    ),
    (
        "In MAPE-K, what does E represent? Return only the word.",
        "Execute"
    ),
    (
        "Return only the British spelling of organization.",
        "organisation"
    ),
    (
        "Return only the British spelling of color.",
        "colour"
    ),
    (
        "Return only the British spelling of analyze.",
        "analyse"
    )
]

model, tokenizer = load_ojp("rc1", 0.25)

report = []

for reasoning in ["high", "auto"]:

    results = []

    print(f"\n=== REASONING: {reasoning} ===", flush=True)

    for question, expected in TESTS:

        result = ask_rc3(
            model,
            tokenizer,
            question,
            reasoning=reasoning,
            fast_path=False,
            enable_tools=False
        )

        passed = (
            result["completed"]
            and result["answer"].strip().casefold()
            == expected.casefold()
        )

        result.update({
            "question": question,
            "expected": expected,
            "passed": passed
        })

        results.append(result)

        print(
            f"{'PASS' if passed else 'FAIL'} | "
            f"{result['reasoning_effort']} | "
            f"{result['seconds']:.2f}s | "
            f"{result['answer']}",
            flush=True
        )

    passed = sum(r["passed"] for r in results)

    summary = {
        "configuration": reasoning,
        "passed": passed,
        "total": len(results),
        "accuracy": 100 * passed / len(results),
        "average_seconds": round(
            sum(r["seconds"] for r in results)
            / len(results), 2
        ),
        "results": results
    }

    report.append(summary)

    Path("benchmarks/rc3-adaptive-reasoning.json").write_text(
        json.dumps(report, indent=2) + "\n"
    )

print("\n=== ADAPTIVE REASONING RESULTS ===")

for summary in report:
    print(json.dumps({
        k: v for k, v in summary.items()
        if k != "results"
    }, indent=2))
