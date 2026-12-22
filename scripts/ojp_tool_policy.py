"""Adaptive tool availability for OJP Model RC3."""

import re

TOOL_PATTERNS = [
    r"\bcalculate\b",
    r"\bcompute\b",
    r"\bcalculator\b",
    r"\barithmetic\b",
    r"\bmultiply\b",
    r"\bmultiplied by\b",
    r"\bdivide\b",
    r"\bdivided by\b",
    r"\bpercentage\b",
    r"\bpercent\b",
    r"\breverse\b.*\b(?:string|characters?|sequence)\b",
    r"\breverse the characters\b",
    r"\bcount\b.*\b(?:words?|characters?)\b",
    r"\bhow many (?:words|characters)\b",
    r"\bconvert\b.*\b(?:uppercase|lowercase)\b",
    r"\buse\b.*\btools?\b",
    r"\b\d+\s*[-+*/]\s*\d+\b"
]

EXPLANATION_PATTERNS = [
    r"^explain how\b",
    r"^describe how\b",
    r"^write\b.*\b(?:code|function|program)\b",
    r"^what is meant by\b"
]


def select_tools(question, mode="auto"):

    if mode not in ("auto", "always", "never"):
        raise ValueError("Invalid tool policy")

    if mode != "auto":
        return {
            "enabled": mode == "always",
            "mode": mode,
            "reason": "explicit"
        }

    text = question.strip()

    if any(
        re.search(pattern, text, re.IGNORECASE)
        for pattern in EXPLANATION_PATTERNS
    ):
        return {
            "enabled": False,
            "mode": mode,
            "reason": "explanatory_request"
        }

    if any(
        re.search(pattern, text, re.IGNORECASE)
        for pattern in TOOL_PATTERNS
    ):
        return {
            "enabled": True,
            "mode": mode,
            "reason": "computational_request"
        }

    return {
        "enabled": False,
        "mode": mode,
        "reason": "direct_inference"
    }
