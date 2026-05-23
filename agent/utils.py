"""
Utility functions for JSON parsing, token estimation, and output formatting.
"""
import json
import re


def extract_json(response):
    """Extract JSON from a model response, handling markdown fences and extra text.

    Uses a robust brace depth tracker that ignores braces inside double quotes,
    supporting arbitrary levels of nesting.
    """
    if not response:
        return ""

    text = response.strip()

    # 1. Try extracting from ```json ... ``` or ``` ... ``` first
    fence_match = re.search(r'```(?:json)?\s*\n?(.*?)\n?\s*```', text, re.DOTALL)
    if fence_match:
        fenced_text = fence_match.group(1).strip()
        start = fenced_text.find("{")
        if start != -1:
            depth = 0
            in_string = False
            escape = False
            for i in range(start, len(fenced_text)):
                ch = fenced_text[i]
                if escape:
                    escape = False
                    continue
                if ch == '\\':
                    escape = True
                    continue
                if ch == '"':
                    in_string = not in_string
                    continue
                if not in_string:
                    if ch == '{':
                        depth += 1
                    elif ch == '}':
                        depth -= 1
                        if depth == 0:
                            return fenced_text[start:i + 1]
        return fenced_text

    # 2. Extract by scanning brace depth (robust for any wrapped/nested JSON)
    start = text.find("{")
    if start != -1:
        depth = 0
        in_string = False
        escape = False
        for i in range(start, len(text)):
            ch = text[i]
            if escape:
                escape = False
                continue
            if ch == '\\':
                escape = True
                continue
            if ch == '"':
                in_string = not in_string
                continue
            if not in_string:
                if ch == '{':
                    depth += 1
                elif ch == '}':
                    depth -= 1
                    if depth == 0:
                        return text[start:i + 1]

    return text


def is_tool_call(response):
    """Check if the response contains a valid tool call JSON."""
    try:
        cleaned = extract_json(response)
        data = json.loads(cleaned)
        return isinstance(data, dict) and "tool" in data
    except (json.JSONDecodeError, TypeError, ValueError):
        return False


def is_complete_json(response):
    """Check if the response contains complete, valid JSON."""
    try:
        cleaned = extract_json(response)
        json.loads(cleaned)
        return True
    except (json.JSONDecodeError, TypeError, ValueError):
        return False


def parse_tool_response(response):
    """Parse a tool call from model response.

    Returns:
        dict with 'tool' and 'args' keys, or None on failure.
    """
    try:
        cleaned = extract_json(response)
        data = json.loads(cleaned)
        if isinstance(data, dict) and "tool" in data:
            return data
        return None
    except (json.JSONDecodeError, TypeError, ValueError):
        return None


def estimate_tokens(text):
    """Approximate token count (roughly 1 token per 4 chars)."""
    return len(text) // 4 if text else 0


def truncate_output(text, max_length=1500):
    """Truncate long outputs, keeping first and last portions."""
    if not text or len(text) <= max_length:
        return text
    half = max_length // 2 - 20
    return (
        text[:half]
        + "\n\n...[TRUNCATED " + str(len(text) - max_length) + " chars]...\n\n"
        + text[-half:]
    )
