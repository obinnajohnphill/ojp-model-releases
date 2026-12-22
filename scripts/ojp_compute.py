"""Deterministic computational tools for OJP Model."""

import ast
import math
import operator
import re


MAX_TEXT_LENGTH = 10000
MAX_EXPRESSION_LENGTH = 256
MAX_NUMBER = 10 ** 100

OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}


def reverse_string(value):
    if not isinstance(value, str):
        raise TypeError("Expected a string")

    if len(value) > MAX_TEXT_LENGTH:
        raise ValueError("Input exceeds permitted length")

    return value[::-1]


def count_characters(value):
    if not isinstance(value, str):
        raise TypeError("Expected a string")

    return len(value)


def count_words(value):
    if not isinstance(value, str):
        raise TypeError("Expected a string")

    return len(value.split())


def checked_number(value):
    if type(value) not in (int, float):
        raise ValueError("Unsupported numeric value")

    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("Non-finite numeric result")

    if abs(value) > MAX_NUMBER:
        raise ValueError("Numeric limit exceeded")

    return value


def evaluate_expression(expression):
    if len(expression) > MAX_EXPRESSION_LENGTH:
        raise ValueError("Expression exceeds permitted length")

    tree = ast.parse(expression, mode="eval")

    if sum(1 for _ in ast.walk(tree)) > 64:
        raise ValueError("Expression too complex")

    def evaluate(node):

        if isinstance(node, ast.Constant):
            return checked_number(node.value)

        if isinstance(node, ast.UnaryOp):

            value = evaluate(node.operand)

            if isinstance(node.op, ast.USub):
                return checked_number(-value)

            if isinstance(node.op, ast.UAdd):
                return value

        if isinstance(node, ast.BinOp):

            operation = type(node.op)

            if operation not in OPERATORS:
                raise ValueError("Unsupported operation")

            left = evaluate(node.left)
            right = evaluate(node.right)

            if operation is ast.Pow:
                if abs(right) > 100 or abs(left) > 10 ** 10:
                    raise ValueError("Exponentiation limit exceeded")

            return checked_number(
                OPERATORS[operation](left, right)
            )

        raise ValueError("Unsupported expression")

    return evaluate(tree.body)


def calculate_percentage(percentage, value):
    return checked_number(
        checked_number(percentage)
        * checked_number(value) / 100
    )


def route_request(question):
    """
    Route narrowly defined computational requests.

    Return None for requests requiring language-model
    inference. Never execute arbitrary user code.
    """

    question = question.strip()

    reverse_patterns = [
        r"Reverse ([A-Za-z0-9_-]+)\. Return only the result\.",
        r"Reverse the character sequence ([A-Za-z0-9_-]+)\. Return only the reversed sequence\.",
        r'Reverse "([^"\n]+)"\. Return only the result\.',
    ]

    for pattern in reverse_patterns:

        match = re.fullmatch(
            pattern, question, flags=re.IGNORECASE
        )

        if match:
            return {
                "tool": "reverse_string",
                "answer": reverse_string(match.group(1))
            }

    match = re.fullmatch(
        r"Calculate (-?\d+) multiplied by (-?\d+)\. Return only the number\.",
        question,
        flags=re.IGNORECASE
    )

    if match:

        result = evaluate_expression(
            f"{match.group(1)} * {match.group(2)}"
        )

        return {
            "tool": "calculate",
            "answer": str(result)
        }

    return None
