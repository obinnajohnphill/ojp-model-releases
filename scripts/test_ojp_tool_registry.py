import json
import time
from pathlib import Path

from ojp_tool_registry import (
    execute_tool,
    get_tool_schemas
)

TESTS = [
    ("reverse_string",
     {"text": "QWERTY"}, True, "YTREWQ"),

    ("reverse_string",
     {"text": "ALGORITHM"}, True, "MHTIROGLA"),

    ("reverse_string",
     {"text": "OJP Model"}, True, "ledoM PJO"),

    ("count_characters",
     {"text": "OJP Model"}, True, 9),

    ("count_words",
     {"text": "OJP Model uses British English"},
     True, 5),

    ("calculate",
     {"expression": "17 * 23"}, True, 391),

    ("calculate",
     {"expression": "(25 + 75) / 4"}, True, 25),

    ("calculate",
     {"expression": "2 ** 10"}, True, 1024),

    ("calculate_percentage",
     {"percentage": 15, "value": 860},
     True, 129),

    ("calculate_percentage",
     {"percentage": 20, "value": 250},
     True, 50),

    ("convert_case",
     {"text": "OJP Model", "mode": "upper"},
     True, "OJP MODEL"),

    ("convert_case",
     {"text": "OJP MODEL", "mode": "lower"},
     True, "ojp model"),

    # Security and validation

    ("unknown_tool", {}, False, None),

    ("reverse_string", {}, False, None),

    ("reverse_string",
     {"text": 123}, False, None),

    ("reverse_string",
     {"text": "test", "extra": True},
     False, None),

    ("reverse_string",
     {"text": "x" * 10001}, False, None),

    ("calculate",
     {"expression": "1 / 0"}, False, None),

    ("calculate",
     {"expression": "2 ** 1000000"},
     False, None),

    ("calculate",
     {"expression": "__import__('os')"},
     False, None),

    ("calculate",
     {"expression": "open('/etc/passwd')"},
     False, None),

    ("calculate_percentage",
     {"percentage": True, "value": 100},
     False, None),

    ("calculate_percentage",
     {"percentage": float("inf"), "value": 100},
     False, None),

    ("convert_case",
     {"text": "test", "mode": "invalid"},
     False, None)
]

results = []
start = time.perf_counter()

for index, (name, args, expected_ok, expected) in enumerate(
    TESTS, 1
):

    result = execute_tool(name, args)

    passed = (
        result["ok"] == expected_ok
        and (
            not expected_ok
            or result.get("result") == expected
        )
    )

    results.append({
        "id": index,
        "tool": name,
        "expected_success": expected_ok,
        "expected_result": expected,
        "actual": result,
        "passed": passed
    })

    print(
        f"{index:02d} | {name} | "
        f"{'PASS' if passed else 'FAIL'}"
    )

passed = sum(r["passed"] for r in results)

report = {
    "component": "OJP RC3 Tool Registry",
    "registered_tools": len(get_tool_schemas()),
    "total": len(results),
    "passed": passed,
    "failed": len(results) - passed,
    "accuracy": 100 * passed / len(results),
    "seconds": round(
        time.perf_counter() - start, 6
    ),
    "results": results
}

Path("benchmarks/ojp-tool-registry.json").write_text(
    json.dumps(report, indent=2) + "\n"
)

print("\n=== TOOL REGISTRY RESULTS ===")

print(json.dumps({
    k: v for k, v in report.items()
    if k != "results"
}, indent=2))

if passed != len(results):
    raise SystemExit(1)
