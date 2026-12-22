"""Adaptive reasoning policy for OJP Model RC3."""

import re

REASONING_LEVELS = {
    "low": 8,
    "medium": 32,
    "high": 256,
    "xhigh": 512
}

COMPLEX_PATTERNS = [
    r"\barchitect(?:ure|ural)?\b",
    r"\bdebug(?:ging)?\b",
    r"\bsecurity\b",
    r"\bcybersecurity\b",
    r"\bconcurrency\b",
    r"\bdeadlock\b",
    r"\bdistributed systems?\b",
    r"\bself-healing\b",
    r"\bmachine learning\b",
    r"\bprove\b",
    r"\bderive\b",
    r"\bcompare\b",
    r"\bevaluate\b",
    r"\banalyse\b",
    r"\banalyze\b",
    r"\bimplement\b",
    r"\bdesign\b",
    r"\boptimise\b",
    r"\boptimize\b",
    r"\bwrite\b.*\bcode\b",
    r"\bpython\b",
    r"\bkubernetes\b",
    r"\bMAPE-K\b"
]

SIMPLE_PATTERNS = [
    r"what is your (?:model )?name\??",
    r"which company customised you\??",
    r"return only the british spelling of [a-z]+\.",
    r"return only this exact identifier: [a-z0-9_-]+"
]


def select_reasoning(question, requested="auto"):

    if requested != "auto":

        if requested not in REASONING_LEVELS:
            raise ValueError("Invalid reasoning level")

        return {
            "effort": requested,
            "strength": REASONING_LEVELS[requested],
            "source": "explicit"
        }

    text = question.strip()

    # Long requests retain high reasoning.
    if len(text) > 1500:
        effort = "high"

    # Identity questions performed better with high reasoning.
    elif re.fullmatch(
        r"what is your (?:model )?name\??",
        text,
        re.IGNORECASE
    ):
        effort = "high"

    # Explicit simple requests take precedence over keywords.
    elif any(
        re.fullmatch(pattern, text, re.IGNORECASE)
        for pattern in SIMPLE_PATTERNS
    ):
        effort = "low"

    # Complex technical requests retain high reasoning.
    elif any(
        re.search(pattern, text, re.IGNORECASE)
        for pattern in COMPLEX_PATTERNS
    ):
        effort = "high"

    else:
        effort = "medium"

    return {
        "effort": effort,
        "strength": REASONING_LEVELS[effort],
        "source": "adaptive"
    }


def escalate_reasoning(current):

    levels = list(REASONING_LEVELS)

    if current not in levels:
        raise ValueError("Invalid reasoning level")

    index = levels.index(current)

    return levels[min(index + 1, len(levels) - 1)]
