"""Validated local tool registry for OJP Model RC3."""

import json
import math

from ojp_compute import (
    reverse_string,
    count_characters,
    count_words,
    evaluate_expression,
    calculate_percentage,
)

MAX_TEXT = 10000
MAX_ARGUMENT_BYTES = 65536


def convert_case(text, mode):
    if mode == "upper":
        return text.upper()

    if mode == "lower":
        return text.lower()

    raise ValueError("Unsupported case conversion")


def string_schema(max_length=MAX_TEXT):
    return {
        "type": "string",
        "maxLength": max_length
    }


def define_tool(name, description, properties, handler):
    return {
        "schema": {
            "type": "function",
            "function": {
                "name": name,
                "description": description,
                "parameters": {
                    "type": "object",
                    "properties": properties,
                    "required": list(properties),
                    "additionalProperties": False
                }
            }
        },
        "handler": handler
    }


REGISTRY = {
    "reverse_string": define_tool(
        "reverse_string",
        "Reverse a string by Unicode code point.",
        {"text": string_schema()},
        reverse_string
    ),

    "count_characters": define_tool(
        "count_characters",
        "Count Unicode code points in a string.",
        {"text": string_schema()},
        count_characters
    ),

    "count_words": define_tool(
        "count_words",
        "Count whitespace-separated words.",
        {"text": string_schema()},
        count_words
    ),

    "calculate": define_tool(
        "calculate",
        "Evaluate a restricted arithmetic expression.",
        {"expression": string_schema(256)},
        evaluate_expression
    ),

    "calculate_percentage": define_tool(
        "calculate_percentage",
        "Calculate a percentage of a numeric value.",
        {
            "percentage": {"type": "number"},
            "value": {"type": "number"}
        },
        calculate_percentage
    ),

    "convert_case": define_tool(
        "convert_case",
        "Convert text to uppercase or lowercase.",
        {
            "text": string_schema(),
            "mode": {
                "type": "string",
                "enum": ["upper", "lower"]
            }
        },
        convert_case
    )
}


def get_tool_schemas():
    return [
        entry["schema"]
        for entry in REGISTRY.values()
    ]


def validate_arguments(name, arguments):

    if name not in REGISTRY:
        raise ValueError("Unknown tool")

    if not isinstance(arguments, dict):
        raise TypeError("Arguments must be an object")

    encoded = json.dumps(
        arguments,
        allow_nan=False
    ).encode("utf-8")

    if len(encoded) > MAX_ARGUMENT_BYTES:
        raise ValueError("Argument size limit exceeded")

    schema = REGISTRY[name]["schema"][
        "function"
    ]["parameters"]

    properties = schema["properties"]

    if set(arguments) != set(schema["required"]):
        raise ValueError(
            "Missing or unexpected arguments"
        )

    for key, value in arguments.items():

        spec = properties[key]

        if spec["type"] == "string":

            if not isinstance(value, str):
                raise TypeError(f"{key} must be a string")

            if len(value) > spec.get("maxLength", MAX_TEXT):
                raise ValueError(f"{key} exceeds length limit")

            if "enum" in spec and value not in spec["enum"]:
                raise ValueError(f"Invalid value for {key}")

        elif spec["type"] == "number":

            if type(value) not in (int, float):
                raise TypeError(f"{key} must be numeric")

            if abs(value) > 10 ** 100:
                raise ValueError(f"{key} exceeds numeric limit")

            if not math.isfinite(value):
                raise ValueError(f"{key} must be finite")

        else:
            raise ValueError("Unsupported argument type")

    return arguments


def execute_tool(name, arguments):

    try:

        validated = validate_arguments(
            name, arguments
        )

        handler = REGISTRY[name]["handler"]

        # Arguments follow the registered schema order.
        ordered = [
            validated[key]
            for key in REGISTRY[name]["schema"][
                "function"
            ]["parameters"]["required"]
        ]

        result = handler(*ordered)

        return {
            "ok": True,
            "tool": name,
            "result": result
        }

    except (
        ValueError,
        TypeError,
        ArithmeticError,
        SyntaxError,
        RecursionError
    ):

        return {
            "ok": False,
            "tool": name,
            "error": "Invalid or unsupported tool request"
        }


if __name__ == "__main__":
    print(json.dumps(get_tool_schemas(), indent=2))
