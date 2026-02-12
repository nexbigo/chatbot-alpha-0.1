"""
Sanitize LLM-produced JSON strings so json.loads() does not fail on
Invalid \\escape or Invalid control character.
Use for math (and other) JSON that contains LaTeX with single backslashes.
"""
import json


def _is_hex(c: str) -> bool:
    return c in "0123456789aAbBcCdDeEfF"


def sanitize_llm_json_string(text: str) -> str:
    """
    Fix JSON string so it can be parsed by json.loads() when the LLM
    outputs LaTeX with single backslashes (e.g. \\theta, \\circ) or
    raw control characters inside string values.

    - Inside a double-quoted string: any \\ not followed by a valid
      JSON escape (", \\, /, b, f, n, r, t, uXXXX) is doubled to \\\\
      so the backslash is literal (e.g. \\theta -> \\\\theta).
    - Raw control characters (ASCII 0-31) inside strings are replaced
      by their JSON escape (\\n, \\t, \\r, or \\uXXXX).
    """
    if not text or not text.strip():
        return text

    result = []
    i = 0
    n = len(text)
    in_string = False
    # When we see \\, we need to look at the next char to decide if valid escape
    after_backslash = False

    while i < n:
        c = text[i]

        if after_backslash:
            after_backslash = False
            if in_string:
                # Valid single-char JSON escapes after \\
                if c in '"\\/bfnrt':
                    result.append("\\")
                    result.append(c)
                    i += 1
                    continue
                # \\uXXXX
                if c == "u" and i + 4 <= n:
                    u_rest = text[i + 1 : i + 5]
                    if all(_is_hex(x) for x in u_rest):
                        result.append("\\u")
                        result.append(u_rest)
                        i += 5
                        continue
                # Invalid escape (e.g. \\c from \\circ, \\t from \\theta): output \\\\ and the char
                result.append("\\")
                result.append("\\")
                result.append(c)
                i += 1
                continue
            else:
                result.append("\\")
                result.append(c)
                i += 1
                continue

        if c == "\\" and in_string:
            after_backslash = True
            i += 1
            continue

        if c == '"':
            # Only unescaped " toggles string state (escaped \" is handled in after_backslash block)
            in_string = not in_string
            result.append(c)
            i += 1
            continue

        if in_string and ord(c) < 32:
            # Replace raw control character with JSON escape
            if c == "\n":
                result.append("\\n")
            elif c == "\r":
                result.append("\\r")
            elif c == "\t":
                result.append("\\t")
            else:
                result.append("\\u{:04x}".format(ord(c)))
            i += 1
            continue

        result.append(c)
        i += 1

    return "".join(result)


def parse_math_json_safe(text: str) -> dict:
    """
    Sanitize the LLM output and parse as JSON. Raises json.JSONDecodeError
    if the result is still invalid (e.g. structural error).
    """
    cleaned = sanitize_llm_json_string(text)
    return json.loads(cleaned)
