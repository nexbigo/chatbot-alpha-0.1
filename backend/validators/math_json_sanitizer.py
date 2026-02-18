"""
Sanitize LLM-produced JSON strings so json.loads() does not fail on
Invalid \\escape or Invalid control character.
Use for math (and other) JSON that contains LaTeX with single backslashes.
"""
import json
import re


def _is_hex(c: str) -> bool:
    return c in "0123456789aAbBcCdDeEfF"


def _repair_missing_quotes(text: str) -> str:
    """
    Repair missing quotes in JSON string values.
    Handles:
    - Missing closing quotes (detected by ending in string state or encountering structural chars)
    - Missing opening quotes (detected by unquoted values after colons)
    
    Uses character-by-character parsing to avoid matching inside strings.
    """
    if not text or not text.strip():
        return text
    
    result = []
    i = 0
    n = len(text)
    in_string = False
    after_backslash = False
    expecting_value = False  # True when we just saw a colon and are outside a string
    
    while i < n:
        c = text[i]
        
        if after_backslash:
            after_backslash = False
            result.append(c)
            i += 1
            continue
        
        if c == '\\' and in_string:
            after_backslash = True
            result.append(c)
            i += 1
            continue
        
        if c == '"':
            if in_string:
                # Closing quote
                in_string = False
            else:
                # Opening quote - check if we were expecting a value
                if expecting_value:
                    expecting_value = False
                in_string = True
            result.append(c)
            i += 1
            continue
        
        if in_string:
            # We're inside a string
            # Check if we should close the string (missing closing quote scenario)
            # This happens when we see structural characters that indicate end of value
            if c == ',' and not after_backslash:
                # Look ahead to see if next is whitespace + quote followed by key pattern
                j = i + 1
                while j < n and text[j] in ' \t\n\r':
                    j += 1
                # Check if we see "key": pattern (quote + identifier + colon)
                if j < n and text[j] == '"':
                    # Look for colon after the quote
                    k = j + 1
                    # Skip identifier characters
                    while k < n and (text[k].isalnum() or text[k] == '_'):
                        k += 1
                    # Skip whitespace
                    while k < n and text[k] in ' \t\n\r':
                        k += 1
                    if k < n and text[k] == ':':
                        # This is a new key - close the previous string
                        result.append('"')
                        in_string = False
                        # Process comma again outside string
                        continue
                elif j < n and text[j] in '}]':
                    # Closing brace after comma (end of last element) - close string
                    result.append('"')
                    in_string = False
                    # Process comma again outside string
                    continue
            
            # Note: We don't close on standalone } or ] here because LaTeX can contain these characters
            # The string will be closed at the end if still open, or when we detect a new key
            
            result.append(c)
            i += 1
            continue
        
        # We're outside a string
        if c == ':':
            result.append(c)
            expecting_value = True
            i += 1
            continue
        
        if expecting_value:
            # We're expecting a value after colon
            if c in ' \t\n\r':
                # Skip whitespace
                result.append(c)
                i += 1
                continue
            
            # Check what kind of value we have
            if c == '"':
                # Value starts with quote - already handled above
                expecting_value = False
                continue
            
            if c in '[{':
                # Value is array or object - no quote needed
                expecting_value = False
                result.append(c)
                i += 1
                continue
            
            if c in '-0123456789':
                # Value starts with number - no quote needed
                expecting_value = False
                result.append(c)
                i += 1
                continue
            
            if c in 'tfn':
                # Could be true, false, or null - check ahead
                lookahead = text[i:i+5].lower()
                if lookahead.startswith('true') or lookahead.startswith('false') or lookahead.startswith('null'):
                    # It's a boolean or null - no quote needed
                    expecting_value = False
                    result.append(c)
                    i += 1
                    continue
            
            # This looks like an unquoted string value - add opening quote
            result.append('"')
            in_string = True
            expecting_value = False
            result.append(c)
            i += 1
            continue
        
        # Not expecting a value - just copy the character
        result.append(c)
        i += 1
    
    # If we ended in a string, add closing quote
    if in_string:
        result.append('"')
    
    return "".join(result)


def sanitize_llm_json_string(text: str) -> str:
    """
    Fix JSON string so it can be parsed by json.loads() when the LLM
    outputs LaTeX with single backslashes (e.g. \\theta, \\circ) or
    raw control characters inside string values.
    
    Now also handles missing quotes and unescaped quotes.

    - Inside a double-quoted string: any \\ not followed by a valid
      JSON escape (", \\, /, b, f, n, r, t, uXXXX) is doubled to \\\\
      so the backslash is literal (e.g. \\theta -> \\\\theta).
    - Raw control characters (ASCII 0-31) inside strings are replaced
      by their JSON escape (\\n, \\t, \\r, or \\uXXXX).
    - Missing quotes are repaired before sanitization.
    """
    if not text or not text.strip():
        return text

    # First, attempt to repair missing quotes
    text = _repair_missing_quotes(text)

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


def _attempt_json_repair(text: str) -> str:
    """
    Attempt to repair common JSON structural issues.
    This is a fallback when initial sanitization fails.
    Focuses on structural issues, not quote issues (handled separately).
    """
    if not text or not text.strip():
        return text
    
    # Remove trailing commas before } or ]
    text = re.sub(r',(\s*[}\]])', r'\1', text)
    
    # Fix missing quotes around object keys (but not if already quoted)
    # Pattern: {key: or ,key:  -> {"key": or ,"key":
    text = re.sub(r'(\{|,)\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*:', r'\1"\2":', text)
    
    return text


def _escape_control_chars_in_strings(s: str) -> str:
    """Escape control characters (e.g. raw newlines) only inside JSON string values."""
    result = []
    i = 0
    in_string = False
    escape_next = False
    while i < len(s):
        c = s[i]
        if escape_next:
            result.append(c)
            escape_next = False
            i += 1
            continue
        if in_string:
            if c == '\\':
                result.append(c)
                escape_next = True
                i += 1
                continue
            if c == '"':
                in_string = False
                result.append(c)
                i += 1
                continue
            if ord(c) < 32:
                if c == '\n':
                    result.append('\\n')
                elif c == '\r':
                    result.append('\\r')
                elif c == '\t':
                    result.append('\\t')
                else:
                    result.append(f'\\u{ord(c):04x}')
                i += 1
                continue
            result.append(c)
            i += 1
            continue
        if c == '"':
            in_string = True
        result.append(c)
        i += 1
    return ''.join(result)


def parse_llm_json(text: str):
    """
    Parse LLM-generated JSON, repairing common quote/format issues.
    Same logic as fix-llm-json.js: try parse, then apply repairs in a loop.

    :param text: Raw JSON string from LLM
    :return: Parsed object (dict/list)
    :raises: json.JSONDecodeError if cannot be repaired
    """
    str_ = text.strip()

    try:
        return json.loads(str_)
    except json.JSONDecodeError:
        pass

    # Quote repairs first, then control-char (so we add missing " before escaping newlines)
    repairs = [
        lambda s: re.sub(r'"(\s*)(\}{|\}^{|\}_{)', r'\1\2', s),
        lambda s: re.sub(r'(\d)"(\s*)(\}{|\}^{|})', r'\1\2\3', s),
        lambda s: re.sub(r'(=)"(\s*)(\}^{|\}{|\}_{)', r'\1\2\3', s),
        lambda s: re.sub(r'([a-zA-Z_])"(\s*)(\}{|\}^{|\}_{)', r'\1\2\3', s),
        lambda s: re.sub(r'(\})"(\s*)(\d|\\|\{)', r'\1\2\3', s),
        lambda s: re.sub(r'([a-zA-Z])\.(\s*),(\s+")', r'\1."\2,\3', s),
        lambda s: re.sub(r'([a-zA-Z0-9$])\.(\s*),(\s+")', r'\1."\2,\3', s),
        lambda s: re.sub(r'(\?|!)(\s*),(\s+")', r'\1"\2,\3', s),
        lambda s: re.sub(r'([a-zA-Z])\.(\s*)\}(\s*)', r'\1."\2}\3', s),
        lambda s: re.sub(r'(\?|!)(\s*)\}(\s*)', r'\1"\2}\3', s),
        lambda s: re.sub(r',(\s*)]', r'\1]', s),
        lambda s: re.sub(r',(\s*)}', r'\1}', s),
        lambda s: re.sub(r'(\\+)"(\s*)(\d|\\|\{|\})', r'\1\2\3', s),
        _escape_control_chars_in_strings,  # after quote fixes: escape raw newlines etc. inside strings
    ]

    max_passes = 5
    for _ in range(max_passes):
        changed = False
        for repair in repairs:
            next_ = repair(str_)
            if next_ != str_:
                str_ = next_
                changed = True
        try:
            return json.loads(str_)
        except json.JSONDecodeError:
            pass
        if not changed:
            break

    # Last attempt: reset and apply minimal repairs once
    str_ = text.strip()
    str_ = _escape_control_chars_in_strings(str_)
    str_ = re.sub(r'"(\s*)(\}{|\}^{|\}_{)', r'\1\2', str_)
    str_ = re.sub(r'(\d)"(\s*)(\}{|\}^{|})', r'\1\2\3', str_)
    str_ = re.sub(r'([a-zA-Z])\.(\s*),(\s+")', r'\1."\2,\3', str_)
    str_ = re.sub(r'([a-zA-Z])\.(\s*)\}(\s*)', r'\1."\2}\3', str_)
    str_ = re.sub(r',(\s*)]', r'\1]', str_)
    str_ = re.sub(r',(\s*)}', r'\1}', str_)

    try:
        return json.loads(str_)
    except json.JSONDecodeError as e:
        raise json.JSONDecodeError(
            f'Could not parse or repair JSON: {e.msg}',
            e.doc,
            e.pos,
        ) from e


def parse_math_json_safe(text: str) -> dict:
    """
    Sanitize the LLM output and parse as JSON.
    Attempts repair if initial parsing fails, including parse_llm_json for quote fixes.
    Raises json.JSONDecodeError if all repair attempts fail.
    """
    # First attempt: standard sanitization (LaTeX backslashes + quote repair)
    cleaned = sanitize_llm_json_string(text)

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    # Second attempt: parse_llm_json on cleaned (fixes lost " and other quote issues)
    try:
        return parse_llm_json(cleaned)
    except json.JSONDecodeError:
        pass

    # Third attempt: additional structural repair then parse
    repaired = _attempt_json_repair(cleaned)
    try:
        return json.loads(repaired)
    except json.JSONDecodeError:
        pass

    # Fourth attempt: parse_llm_json on original text (in case sanitization changed something)
    try:
        return parse_llm_json(text)
    except json.JSONDecodeError:
        pass

    # Fifth attempt: structural repair on original, then sanitize, then parse_llm_json
    repaired_original = _attempt_json_repair(text)
    repaired_original = sanitize_llm_json_string(repaired_original)
    try:
        return json.loads(repaired_original)
    except json.JSONDecodeError:
        pass

    try:
        return parse_llm_json(repaired_original)
    except json.JSONDecodeError as final_error:
        raise json.JSONDecodeError(
            f"Failed to parse JSON after multiple repair attempts. "
            f"Last error: {str(final_error)}. "
            f"Original text (first 300 chars): {text[:300]}... "
            f"Cleaned text (first 300 chars): {cleaned[:300]}...",
            final_error.doc,
            final_error.pos,
        ) from final_error  