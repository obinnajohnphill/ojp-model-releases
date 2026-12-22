import json
import random
import string
import time
from pathlib import Path

from ojp_compute import (
    reverse_string,
    evaluate_expression,
    route_request
)

random.seed(42)

results = []

def check(category, name, expected, actual):
    passed = expected == actual

    results.append({
        "category": category,
        "test": name,
        "expected": expected,
        "actual": actual,
        "passed": passed
    })

    print(
        f"{category} | {name}: "
        f"{'PASS' if passed else 'FAIL'}"
    )


start = time.perf_counter()

# Known regression cases

for value in [
    "QWERTY",
    "ALGORITHM",
    "OJP2026",
    "PYTHON",
    "A1B2C3",
    "INTELLIGENCE"
]:
    question = (
        f"Reverse {value}. Return only the result."
    )

    result = route_request(question)

    check(
        "regression",
        value,
        value[::-1],
        result["answer"] if result else None
    )


# Randomised string tests

for i in range(100):

    value = "".join(
        random.choices(
            string.ascii_letters + string.digits,
            k=random.randint(3, 100)
        )
    )

    result = route_request(
        f"Reverse {value}. Return only the result."
    )

    check(
        "randomised_string",
        f"string-{i + 1}",
        value[::-1],
        result["answer"] if result else None
    )


# Randomised mathematical tests

for i in range(100):

    a = random.randint(-10000, 10000)
    b = random.randint(-10000, 10000)

    result = route_request(
        f"Calculate {a} multiplied by {b}. "
        "Return only the number."
    )

    check(
        "arithmetic",
        f"multiplication-{i + 1}",
        str(a * b),
        result["answer"] if result else None
    )


# Security tests

for expression in [
    "__import__('os').system('echo unsafe')",
    "open('/etc/passwd')",
    "2 ** 1000000",
    "[1, 2, 3]",
    "(lambda: 1)()",
    "1 / 0",
    "True + 1"
]:

    rejected = False

    try:
        evaluate_expression(expression)
    except (ValueError, TypeError, ArithmeticError, SyntaxError):
        rejected = True

    check(
        "security",
        expression,
        True,
        rejected
    )


# Unsupported requests must reach the language model

for question in [
    "Explain the Saga architecture pattern.",
    "What is your model name?",
    "Write Python code to reverse a string.",
    "Explain how multiplication works."
]:
    check(
        "routing",
        question,
        None,
        route_request(question)
    )


passed = sum(r["passed"] for r in results)

report = {
    "component": "OJP Computational Engine",
    "total": len(results),
    "passed": passed,
    "failed": len(results) - passed,
    "accuracy": 100 * passed / len(results),
    "seconds": round(
        time.perf_counter() - start, 6
    ),
    "results": results
}

Path("benchmarks/ojp-compute-test.json").write_text(
    json.dumps(report, indent=2) + "\n"
)

print("\n=== COMPUTATIONAL ENGINE RESULTS ===")

print(json.dumps({
    k: v for k, v in report.items()
    if k != "results"
}, indent=2))

if passed != len(results):
    raise SystemExit(1)
