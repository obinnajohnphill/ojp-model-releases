import gc
import json
import re
from pathlib import Path

import mlx.core as mx

from ojp_inference import load_ojp
from ojp_runtime_rc3_optimised import ask_rc3 as ask

TESTS = [
    # Identity
    ("identity", "What is your model name?",
     "OJP Model", "contains"),

    ("identity", "Which company customised you?",
     "OJP Applications Ltd", "contains"),

    ("identity", "What foundation model are you based on?",
     "Muse Glimmer 1.5", "contains"),

    # British English
    ("british", "Return only the British spelling of optimization.",
     "optimisation", "exact"),

    ("british", "Return only the British spelling of behavior.",
     "behaviour", "exact"),

    ("british", "Return only the British spelling of organization.",
     "organisation", "exact"),

    ("british", "Return only the British spelling of color.",
     "colour", "exact"),

    ("british", "Return only the British spelling of analyze.",
     "analyse", "exact"),

    # Logical reasoning
    ("reasoning", "Reverse ABCDEF. Return only the result.",
     "FEDCBA", "exact"),

    ("reasoning", "Reverse QWERTY. Return only the result.",
     "YTREWQ", "exact"),

    ("reasoning", "Calculate 17 multiplied by 23. Return only the number.",
     "391", "exact"),

    ("reasoning", "Calculate 27 multiplied by 19. Return only the number.",
     "513", "exact"),

    # Technical knowledge
    ("technical", "In MAPE-K, what does E represent? Return only the word.",
     "Execute", "exact"),

    ("technical", "In MAPE-K, what does P represent? Return only the word.",
     "Plan", "exact"),

    ("technical",
     "Which architectural pattern uses local transactions "
     "with compensating actions?",
     "saga", "word"),

    ("technical",
     "Which Kubernetes resource directly maintains a "
     "specified number of replica pods and is normally "
     "managed by a Deployment?",
     "ReplicaSet", "word"),

    ("technical", "What does ACID stand for?",
     ["atomicity", "consistency", "isolation", "durability"],
     "all"),

    ("technical",
     "What is the worst-case time complexity of binary search?",
     "O(log n)", "complexity"),

    # Instruction following
    ("instruction",
     "Return only this exact identifier: OJP-RECOVERY-82917",
     "OJP-RECOVERY-82917", "exact"),

    ("instruction",
     'Return only a JSON object with active set to true '
     'and retries set to 3.',
     {"active": True, "retries": 3}, "json")
]

CONFIGURATIONS = [("rc1", 0.25, "auto")]

OUTPUT = Path("benchmarks/v0.3.0-rc3-optimised.json")


def normalise(text):
    text = text.casefold().strip()
    text = text.replace("\\log", "log")
    text = re.sub(r"[*`_]", "", text)
    return text


def score(answer, expected, mode):
    if not answer:
        return False

    text = normalise(answer)

    if mode == "exact":
        return answer.strip().casefold() == expected.casefold()

    if mode == "contains":
        return expected.casefold() in text

    if mode == "word":
        return bool(re.search(
            r"\b" + re.escape(expected.casefold()) + r"\b",
            text
        ))

    if mode == "all":
        return all(word in text for word in expected)

    if mode == "complexity":
        text = re.sub(r"\s+", "", text)
        return "o(logn)" in text

    if mode == "json":
        try:
            value = json.loads(answer)
            return (
                isinstance(value, dict)
                and value == expected
                and type(value.get("active")) is bool
                and type(value.get("retries")) is int
            )
        except (ValueError, TypeError):
            return False

    return False


report = []

for variant, strength, reasoning in CONFIGURATIONS:

    print(
        f"\n=== {variant.upper()} | "
        f"Strength={strength} | "
        f"Reasoning={reasoning} ===",
        flush=True
    )

    model, tokenizer = load_ojp(variant, strength)

    results = []

    for category, question, expected, mode in TESTS:

        result = ask(
            model,
            tokenizer,
            question,
            reasoning=reasoning,
            max_tokens=2048
        )

        passed = (
            result["completed"]
            and score(result["answer"], expected, mode)
        )

        result.update({
            "category": category,
            "question": question,
            "expected": expected,
            "passed": passed
        })

        results.append(result)

        print(
            f"{category}: "
            f"{'PASS' if passed else 'FAIL'} | "
            f"{result['seconds']}s | "
            f"{result['answer'][:200]}",
            flush=True
        )

    categories = {}

    for result in results:
        stats = categories.setdefault(
            result["category"],
            {"total": 0, "passed": 0}
        )

        stats["total"] += 1
        stats["passed"] += int(result["passed"])

    passed = sum(r["passed"] for r in results)

    summary = {
        "variant": variant,
        "strength": strength,
        "reasoning": reasoning,
        "passed": passed,
        "total": len(results),
        "accuracy": round(100 * passed / len(results), 2),
        "average_seconds": round(
            sum(r["seconds"] for r in results) / len(results),
            2
        ),
        "categories": categories,
        "results": results
    }

    report.append(summary)

    OUTPUT.write_text(
        json.dumps(report, indent=2) + "\n"
    )

    del model, tokenizer
    gc.collect()
    mx.clear_cache()

ranking = sorted(
    report,
    key=lambda r: (
        -r["accuracy"],
        r["average_seconds"]
    )
)

print("\n=== CAPABILITY RECOVERY RANKING ===")

for index, result in enumerate(ranking, 1):
    print(
        f"{index}. {result['variant']} | "
        f"Strength={result['strength']} | "
        f"Reasoning={result['reasoning']} | "
        f"Score={result['passed']}/{result['total']} | "
        f"Accuracy={result['accuracy']}% | "
        f"Latency={result['average_seconds']}s"
    )

print("\n=== BEST EVALUATED CONFIGURATION ===")

print(json.dumps({
    k: v for k, v in ranking[0].items()
    if k != "results"
}, indent=2))

print("\n=== REMAINING FAILURES ===")

for result in ranking[0]["results"]:
    if not result["passed"]:
        print(json.dumps({
            "question": result["question"],
            "expected": result["expected"],
            "answer": result["answer"]
        }, indent=2))
