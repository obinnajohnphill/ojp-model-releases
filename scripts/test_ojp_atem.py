import json
import unittest
from pathlib import Path

from ojp_atem import parse_generation


def invocation(name, parameters, recipient=None):

    body = "".join(
        f'<atem:parameter name="{key}">'
        f'{value}</atem:parameter>\n'
        for key, value in parameters
    )

    return (
        f'to={recipient or name}<|message|>'
        '<atem:function_calls>\n'
        f'<atem:invoke name="{name}">\n'
        f'{body}'
        '</atem:invoke>\n'
        '</atem:function_calls>'
    )


class ATEMTests(unittest.TestCase):

    def test_final_response(self):
        result = parse_generation(
            "to=user<|message|>OJP Model"
        )
        self.assertEqual(result["answer"], "OJP Model")

    def test_reasoning_separation(self):
        result = parse_generation(
            "to=self<|message|>Internal reasoning"
            "<|eom|><|start|>assistant "
            "to=user<|message|>42"
        )
        self.assertEqual(result["answer"], "42")

    def test_reverse(self):
        result = parse_generation(
            invocation(
                "reverse_string",
                [("text", "QWERTY")]
            )
        )
        self.assertEqual(
            result["calls"][0]["arguments"],
            {"text": "QWERTY"}
        )

    def test_numeric_arguments(self):
        result = parse_generation(
            invocation(
                "calculate_percentage",
                [("percentage", "15"), ("value", "860")]
            )
        )
        self.assertEqual(
            result["calls"][0]["arguments"],
            {"percentage": 15, "value": 860}
        )

    def test_preserve_whitespace(self):
        result = parse_generation(
            invocation(
                "reverse_string",
                [("text", "  OJP Model  ")]
            )
        )
        self.assertEqual(
            result["calls"][0]["arguments"]["text"],
            "  OJP Model  "
        )

    def test_multiple_calls(self):
        raw = (
            invocation("calculate", [("expression", "2+2")])
            + "<|eom|><|start|>assistant "
            + invocation("reverse_string", [("text", "ABC")])
        )
        self.assertEqual(
            len(parse_generation(raw)["calls"]), 2
        )

    def test_unknown_tool(self):
        with self.assertRaises(ValueError):
            parse_generation(
                invocation("shell", [("command", "ls")])
            )

    def test_duplicate_arguments(self):
        with self.assertRaises(ValueError):
            parse_generation(
                invocation(
                    "reverse_string",
                    [("text", "ABC"), ("text", "XYZ")]
                )
            )

    def test_recipient_mismatch(self):
        with self.assertRaises(ValueError):
            parse_generation(
                invocation(
                    "reverse_string",
                    [("text", "ABC")],
                    recipient="calculate"
                )
            )

    def test_missing_arguments(self):
        with self.assertRaises(ValueError):
            parse_generation(
                invocation("reverse_string", [])
            )

    def test_extra_arguments(self):
        with self.assertRaises(ValueError):
            parse_generation(
                invocation(
                    "reverse_string",
                    [("text", "ABC"), ("extra", "XYZ")]
                )
            )

    def test_incomplete_invocation(self):
        with self.assertRaises(ValueError):
            parse_generation(
                'to=calculate<|message|>'
                '<atem:function_calls>'
            )

    def test_invalid_numeric_argument(self):
        with self.assertRaises((ValueError, TypeError)):
            parse_generation(
                invocation(
                    "calculate_percentage",
                    [("percentage", "true"), ("value", "100")]
                )
            )

    def test_plain_answer(self):
        self.assertEqual(
            parse_generation("Hello")["answer"],
            "Hello"
        )


if __name__ == "__main__":

    suite = unittest.defaultTestLoader.loadTestsFromTestCase(
        ATEMTests
    )

    result = unittest.TextTestRunner(
        verbosity=2
    ).run(suite)

    failed = len(result.failures) + len(result.errors)

    report = {
        "component": "OJP ATEM Parser",
        "total": result.testsRun,
        "passed": result.testsRun - failed,
        "failed": failed
    }

    Path("benchmarks/ojp-atem-parser.json").write_text(
        json.dumps(report, indent=2) + "\n"
    )

    print(json.dumps(report, indent=2))

    raise SystemExit(0 if result.wasSuccessful() else 1)
