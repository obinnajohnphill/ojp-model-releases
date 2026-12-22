"""Native ATEM protocol parser for OJP Model RC3."""

import json
import re

from ojp_tool_registry import REGISTRY, validate_arguments

MAX_RESPONSE_LENGTH = 131072

MESSAGE = re.compile(
    r"(?:<\|start\|>assistant\s+|^)"
    r"to=([A-Za-z0-9_.-]+)<\|message\|>"
)

INVOCATION = re.compile(
    r'<atem:function_calls>\s*'
    r'<atem:invoke name="([A-Za-z0-9_.-]+)">\s*'
    r'(.*?)'
    r'</atem:invoke>\s*'
    r'</atem:function_calls>',
    re.DOTALL
)

PARAMETER = re.compile(
    r'<atem:parameter name="([A-Za-z0-9_]+)">'
    r'(.*?)'
    r'</atem:parameter>',
    re.DOTALL
)


def parse_invocation(body, recipient):

    match = INVOCATION.fullmatch(body.strip())

    if not match:
        raise ValueError("Malformed ATEM invocation")

    name, parameter_body = match.groups()

    if name not in REGISTRY:
        raise ValueError("Unknown tool")

    if recipient not in (name, "tool"):
        raise ValueError("Recipient mismatch")

    properties = REGISTRY[name]["schema"][
        "function"
    ]["parameters"]["properties"]

    arguments = {}
    position = 0

    for parameter in PARAMETER.finditer(parameter_body):

        if parameter_body[position:parameter.start()].strip():
            raise ValueError("Unexpected parameter content")

        key, value = parameter.groups()

        if key in arguments:
            raise ValueError("Duplicate argument")

        if key not in properties:
            raise ValueError("Unknown argument")

        if "<atem:" in value or "</atem:" in value:
            raise ValueError("Nested protocol content")

        if properties[key]["type"] == "number":
            value = json.loads(value)

        arguments[key] = value
        position = parameter.end()

    if parameter_body[position:].strip():
        raise ValueError("Unexpected trailing content")

    validate_arguments(name, arguments)

    return {
        "name": name,
        "arguments": arguments
    }


def parse_generation(raw):

    if len(raw) > MAX_RESPONSE_LENGTH:
        raise ValueError("Response size limit exceeded")

    matches = list(MESSAGE.finditer(raw))

    if not matches:

        if any(x in raw for x in (
            "<atem:", "<|", "to="
        )):
            raise ValueError("Malformed message protocol")

        return {
            "answer": raw.strip(),
            "calls": [],
            "reasoning": "",
            "commentary": ""
        }

    if raw[:matches[0].start()].strip():
        raise ValueError("Unexpected message prefix")

    answer = ""
    calls = []
    reasoning = []
    commentary = []

    for index, match in enumerate(matches):

        recipient = match.group(1)

        end = (
            matches[index + 1].start()
            if index + 1 < len(matches)
            else len(raw)
        )

        body = raw[match.end():end]

        body = re.sub(
            r"(?:<\|(?:eom|eot|end)\|>\s*)+$",
            "",
            body
        )

        if "<|" in body:
            raise ValueError("Unexpected control token")

        if recipient == "self":
            reasoning.append(body)

        elif recipient == "commentary":
            commentary.append(body)

        elif recipient == "user":

            if answer or calls:
                raise ValueError(
                    "Ambiguous final response"
                )

            answer = body.strip()

        else:

            if answer:
                raise ValueError(
                    "Tool call after final response"
                )

            calls.append(
                parse_invocation(body, recipient)
            )

    return {
        "answer": answer,
        "calls": calls,
        "reasoning": "\n".join(reasoning),
        "commentary": "\n".join(commentary)
    }
